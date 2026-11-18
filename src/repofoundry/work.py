"""连接接入项目配置、事件存储与 Work 投影的服务层。

CLI 将用户输入交给此层；此层不负责终端输出，也不执行项目的验证命令。
"""
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

import yaml

from repofoundry.models import DevelopmentEvent, ProjectManifest
from repofoundry.store import EventStore, StoreError, project


class WorkService:
    """以一个接入项目根目录为作用域，提供 M1 Work 操作。"""

    def __init__(self, root: Path):
        """读取 Manifest，并将相对存储路径解析到接入项目根目录。"""
        self.root = root.resolve()
        with (self.root / ".foundation" / "project.yaml").open(encoding="utf-8") as f:
            self.manifest = ProjectManifest.model_validate(yaml.safe_load(f))
        if not {"work", "checkpoint"}.issubset(self.manifest.capabilities):
            raise StoreError("Manifest must declare work and checkpoint capabilities")
        self.store = EventStore(self.root / self.manifest.event_store)

    def record(self, work_id: UUID, event_type: str, payload: dict, source: str = "cli", assertion_kind: str = "human-judgment"):
        # 为一次新操作生成事件元数据；底层提交成功后才返回事件。
        event = DevelopmentEvent(event_id=uuid4(), project_id=self.manifest.project_id,
            work_id=work_id, schema_version="0.1", occurred_at=datetime.now(timezone.utc),
            source=source, event_type=event_type, assertion_kind=assertion_kind, payload=payload)
        self.store.append([event])
        return event

    def status(self):
        """从已持久化事件重建当前 Work 状态。"""
        return project(self.store.events(self.manifest.project_id))

    def import_events(self, lines):
        """先解析并检查所有输入，再交给存储层进行原子追加。"""
        events = [DevelopmentEvent.model_validate_json(line) for line in lines if line.strip()]
        if any(e.project_id != self.manifest.project_id for e in events):
            raise StoreError("Imported event belongs to another project")
        return self.store.append(events)
