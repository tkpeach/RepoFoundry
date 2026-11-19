"""SQLite 事件追加与状态重建。

每次写入在同一事务内先重放验证再追加；读取时按 SQLite 序号重放，
不运行事件中引用的命令。JSONL 导入复用同一写入路径。
"""
import json
import sqlite3
from pathlib import Path
from typing import Iterable

from repofoundry.models import DevelopmentEvent, VerificationStatus, WorkRecord


class StoreError(ValueError):
    """事件冲突或事件流不满足 Work 状态规则。"""

    pass


def project(events):
    """将一个项目按追加顺序排列的事件重放为 Work ID 到当前状态的映射。"""
    works = {}
    for e in events:
        key = str(e.work_id)
        p = e.payload
        try:
            if e.event_type == "WorkOpened":
                if key in works:
                    raise StoreError("Work already exists")
                works[key] = WorkRecord(work_id=e.work_id, title=p["title"], status="open")
            else:
                if key not in works:
                    raise StoreError("Work does not exist")
                w = works[key]
                if w.status == "closed":
                    raise StoreError("Work is closed")
                if e.event_type == "VerificationCriteriaSet":
                    if any(not isinstance(p.get(k), str) or not p[k].strip() for k in ("criteria", "reason")):
                        raise StoreError("Criteria and reason must be non-empty")
                    if p.get("previous_criteria_event_id") != (str(w.verification_criteria_event_id) if w.verification_criteria_event_id else None):
                        raise StoreError("Previous criteria reference does not match current criteria")
                    w.verification_criteria = p["criteria"]
                    w.verification_criteria_event_id = e.event_id
                    # 旧验证结果不能证明新条件成立。
                    w.verification_status = VerificationStatus.unknown
                    w.verification_scope = ""
                    w.evidence = []
                # Checkpoint 更新最近一次记录的内容；原始历史仍保留在事件流中。
                elif e.event_type == "CheckpointRecorded":
                    if p["status"] != "open":
                        raise StoreError("Checkpoint status must be open")
                    if any(not isinstance(p[k], str) or not p[k].strip() for k in ("progress", "verification_scope")):
                        raise StoreError("Progress and verification scope are required")
                    if not isinstance(p["evidence"], list) or not p["evidence"] or any(not isinstance(x, str) or not x.strip() for x in p["evidence"]):
                        raise StoreError("At least one evidence reference is required")
                    if "criteria_event_id" in p and p["criteria_event_id"] != (str(w.verification_criteria_event_id) if w.verification_criteria_event_id else None):
                        raise StoreError("Checkpoint references outdated verification criteria")
                    w.progress = p["progress"]
                    w.verification_status = VerificationStatus(p["verification_status"])
                    w.verification_scope = p["verification_scope"]
                    w.unresolved = p["unresolved"]
                    w.evidence = p["evidence"]
                    # Revalidate types after applying untrusted imported payloads.
                    works[key] = WorkRecord.model_validate(w.model_dump())
                elif e.event_type == "WorkStatusChanged":
                    if p["status"] != "closed":
                        raise StoreError("Unsupported work status")
                    w.status = "closed"
                    w.close_reason = p.get("reason")
                elif e.event_type == "EvidenceAttached":
                    evidence = p["evidence"]
                    if not isinstance(evidence, str) or not evidence:
                        raise StoreError("Evidence must be a non-empty string")
                    # 附加证据保留在历史事件中，不改变最近检查点的状态投影。
        except (KeyError, TypeError, ValueError) as exc:
            raise StoreError(f"Invalid {e.event_type} event: {exc}") from exc
    return works


class EventStore:
    """负责单个事件存储的持久化；event_id 在数据库内唯一。"""

    def __init__(self, path: Path, close_validator=None, committed_observer=None):
        self.path = path
        self.close_validator = close_validator
        self.committed_observer = committed_observer
        self.observer_failures = []

    def connect(self):
        """按需创建数据库和事件表；不创建项目 Manifest。"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE, body TEXT NOT NULL)")
        return db

    @staticmethod
    def _events(db):
        return [DevelopmentEvent.model_validate_json(row[0]) for row in db.execute(
            "SELECT body FROM events ORDER BY seq")]

    def events(self):
        """读取一个接入项目的完整事件流，供重放和导出使用。"""
        db = self.connect()
        try:
            events = self._events(db)
            self._check_legacy(events)
            return events
        finally:
            db.close()

    @staticmethod
    def _check_legacy(events):
        # 旧版同一数据库可能包含多个项目流；不能静默合并这些历史数据。
        ids = {e.project_id for e in events if e.project_id is not None}
        if len(ids) > 1:
            raise StoreError("Legacy store contains multiple project IDs; separate the streams before use")

    def append(self, events: Iterable[DevelopmentEvent]):
        """整批原子追加；同 ID 同内容视为重试，不同内容视为冲突。"""
        events = list(events)
        self.observer_failures = []
        db = self.connect()
        try:
            # 获取写锁后再检查已有事件和流状态，避免并发写入绕过检查。
            db.execute("BEGIN IMMEDIATE")
            existing_events = self._events(db)
            self._check_legacy(existing_events + events)
            legacy_column = any(row[1] == "project_id" for row in db.execute("PRAGMA table_info(events)"))
            added = 0
            committed = []
            for e in events:
                body = json.dumps(e.model_dump(mode="json", exclude_unset=True), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                existing = db.execute("SELECT body FROM events WHERE event_id = ?", (str(e.event_id),)).fetchone()
                if existing:
                    if DevelopmentEvent.model_validate_json(existing[0]).model_dump(mode="json") != e.model_dump(mode="json"):
                        raise StoreError(f"Event ID conflict: {e.event_id}")
                    continue
                # 写锁内依据最新投影校验，防止并发条件变更绕过关闭门禁。
                existing_stream = self._events(db)
                current = project(existing_stream)
                w = current.get(str(e.work_id))
                if e.event_type == "CheckpointRecorded" and w and w.verification_criteria_event_id:
                    if e.payload.get("criteria_event_id") != str(w.verification_criteria_event_id):
                        raise StoreError("Checkpoint must reference the current verification criteria")
                is_close = e.event_type == "WorkStatusChanged" and e.payload.get("status") == "closed"
                if is_close:
                    problems = []
                    reason = e.payload.get("reason")
                    if not isinstance(reason, str) or not reason.strip():
                        problems.append("close reason is required")
                    if not w or not w.verification_criteria_event_id:
                        problems.append("verification criteria are required")
                    if not w or w.verification_status != VerificationStatus.passed:
                        problems.append("current verification criteria must be recorded as passed")
                    if problems:
                        raise StoreError("Cannot close work: " + "; ".join(problems))
                # 在扩展之前校验事件及状态转换。
                project(existing_stream + [e])
                if is_close and self.close_validator:
                    self.close_validator(w, e)
                if legacy_column:
                    # 旧表的 NOT NULL 列保留，仅为兼容旧表结构，不参与读取过滤。
                    db.execute("INSERT INTO events(event_id, project_id, body) VALUES (?, ?, ?)",
                               (str(e.event_id), e.project_id or "", body))
                else:
                    db.execute("INSERT INTO events(event_id, body) VALUES (?, ?)", (str(e.event_id), body))
                added += 1
                committed.append(e)
            db.commit()
            # 事务已经提交：观察失败只能单独报告，不能伪装为写入失败。
            if self.committed_observer:
                for e in committed:
                    if e.event_type in ("WorkOpened", "VerificationCriteriaSet", "CheckpointRecorded", "WorkStatusChanged"):
                        try:
                            self.observer_failures.extend(self.committed_observer(e))
                        except Exception as exc:
                            self.observer_failures.append({"source": "observer", "event_id": str(e.event_id), "error": str(exc)})
            return added
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
