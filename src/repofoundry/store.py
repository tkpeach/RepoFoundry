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
                works[key] = WorkRecord(work_id=e.work_id, project_id=e.project_id,
                                        title=p["title"], status="open")
            else:
                if key not in works:
                    raise StoreError("Work does not exist")
                w = works[key]
                if w.status == "closed":
                    raise StoreError("Work is closed")
                # Checkpoint 更新最近一次记录的内容；原始历史仍保留在事件流中。
                if e.event_type == "CheckpointRecorded":
                    if p["status"] != "open":
                        raise StoreError("Checkpoint status must be open")
                    if any(not isinstance(p[k], str) or not p[k].strip() for k in ("progress", "verification_scope")):
                        raise StoreError("Progress and verification scope are required")
                    if not isinstance(p["evidence"], list) or not p["evidence"] or any(not isinstance(x, str) or not x.strip() for x in p["evidence"]):
                        raise StoreError("At least one evidence reference is required")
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
                elif e.event_type == "EvidenceAttached":
                    evidence = p["evidence"]
                    if not isinstance(evidence, str) or not evidence:
                        raise StoreError("Evidence must be a non-empty string")
                    w.evidence.append(evidence)
        except (KeyError, TypeError, ValueError) as exc:
            raise StoreError(f"Invalid {e.event_type} event: {exc}") from exc
    return works


class EventStore:
    """负责事件持久化；project_id 隔离事件流，event_id 在数据库内唯一。"""

    def __init__(self, path: Path):
        self.path = path

    def connect(self):
        """按需创建数据库和事件表；不创建项目 Manifest。"""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE, project_id TEXT NOT NULL, body TEXT NOT NULL)")
        return db

    @staticmethod
    def _events(db, project_id):
        return [DevelopmentEvent.model_validate_json(row[0]) for row in db.execute(
            "SELECT body FROM events WHERE project_id = ? ORDER BY seq", (project_id,))]

    def events(self, project_id):
        """读取一个接入项目的完整事件流，供重放和导出使用。"""
        db = self.connect()
        try:
            return self._events(db, project_id)
        finally:
            db.close()

    def append(self, events: Iterable[DevelopmentEvent]):
        """整批原子追加；同 ID 同内容视为重试，不同内容视为冲突。"""
        events = list(events)
        db = self.connect()
        try:
            # 获取写锁后再检查已有事件和流状态，避免并发写入绕过检查。
            db.execute("BEGIN IMMEDIATE")
            added = 0
            for e in events:
                body = json.dumps(e.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                existing = db.execute("SELECT body FROM events WHERE event_id = ?", (str(e.event_id),)).fetchone()
                if existing:
                    if json.loads(existing[0]) != json.loads(body):
                        raise StoreError(f"Event ID conflict: {e.event_id}")
                    continue
                # Reject invalid streams before inserting, including events after close.
                project(self._events(db, e.project_id) + [e])
                db.execute("INSERT INTO events(event_id, project_id, body) VALUES (?, ?, ?)",
                           (str(e.event_id), e.project_id, body))
                added += 1
            db.commit()
            return added
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
