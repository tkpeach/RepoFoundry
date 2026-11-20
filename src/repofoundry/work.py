"""连接接入项目配置、事件存储与 Work 投影的服务层。

CLI 将用户输入交给此层；此层不负责终端输出，也不执行项目的验证命令。
"""
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

import yaml

from repofoundry.models import DevelopmentEvent, ProjectManifest
from repofoundry.store import EventStore, StoreError, project


WORK_CAPABILITIES = frozenset({"work", "checkpoint"})


def read_project_manifest(root: Path) -> ProjectManifest:
    with (root / ".foundation" / "project.yaml").open(encoding="utf-8") as stream:
        return ProjectManifest.model_validate(yaml.safe_load(stream))


class WorkService:
    """以一个接入项目根目录为作用域，提供 Work 操作和跨会话上下文。"""

    def __init__(self, root: Path, extensions=None, *, manifest: Optional[ProjectManifest] = None):
        """读取 Manifest，并将相对存储路径解析到接入项目根目录。"""
        self.root = root.resolve()
        self.manifest = manifest if manifest is not None else read_project_manifest(self.root)
        if not WORK_CAPABILITIES.issubset(self.manifest.capabilities):
            raise StoreError("Manifest must declare work and checkpoint capabilities")
        from repofoundry.work_extensions import WorkExtensions
        self.extensions = extensions if extensions is not None else WorkExtensions()
        self.store = EventStore(self.root / self.manifest.event_store, self.extensions.close, self.extensions.observe)

    def record(self, work_id: UUID, event_type: str, payload: dict, source: str = "cli", assertion_kind: str = "human-judgment"):
        # 条件引用进入事件；事务内再次校验，以检测并发变更。
        if event_type in ("VerificationCriteriaSet", "CheckpointRecorded"):
            current = self.status().get(str(work_id))
            if current:
                criteria_id = str(current.verification_criteria_event_id) if current.verification_criteria_event_id else None
                payload = dict(payload)
                if event_type == "VerificationCriteriaSet":
                    payload["previous_criteria_event_id"] = criteria_id
                else:
                    if criteria_id:
                        payload["criteria_event_id"] = criteria_id
                    if current.status == "open":
                        annotations = self.extensions.annotations(current, payload)
                        if annotations:
                            payload["checkpoint_annotations"] = annotations
        # 为一次新操作生成事件元数据；底层提交成功后才返回事件。
        event = DevelopmentEvent(event_id=uuid4(),
            work_id=work_id, schema_version="0.1", occurred_at=datetime.now(timezone.utc),
            source=source, event_type=event_type, assertion_kind=assertion_kind, payload=payload)
        self.store.append([event])
        return event

    def status(self):
        """从已持久化事件重建当前 Work 状态。"""
        return project(self.store.events())

    @property
    def observer_failures(self):
        """最近一次追加提交后的观察失败，不影响已提交的记录。"""
        return list(self.store.observer_failures)

    def checkpoint_suggestions(self, work_id: UUID, payload: dict):
        """仅返回附来源的建议，不改变记录或自动写入事件。"""
        current = self.status().get(str(work_id))
        if current is None:
            raise StoreError("Work does not exist")
        if current.status != "open":
            raise StoreError("Work is closed")
        return self.extensions.suggestions(current, payload)

    def context(self, work_id=None, require_open=False, include_history=False, *, read_only=False):
        """从单次事件读取重建状态和上下文，保持同一个视图。"""
        from repofoundry.context import build_context
        from repofoundry.history import read_events
        events = read_events(self.store) if read_only else self.store.events()
        return self.extensions.context(build_context(events, work_id, require_open, include_history))

    def import_events(self, lines):
        """先解析并检查所有输入，再交给存储层进行原子追加。"""
        events = [DevelopmentEvent.model_validate_json(line) for line in lines if line.strip()]
        return self.store.append(events)
