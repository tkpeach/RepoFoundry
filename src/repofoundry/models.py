"""接入契约和事件数据模型。

Manifest 决定项目身份和存储位置；DevelopmentEvent 是存储的原始记录；
WorkRecord 是重放事件后的状态。CLI 同时从这些模型生成 JSON Schema。
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    """拒绝未声明字段，避免配置或事件中的拼写错误被悄然忽略。"""

    model_config = ConfigDict(extra="forbid")


class VerificationStatus(str, Enum):
    """区分实际结果、未执行和无法确定的状态；不自行运行验证。"""

    passed = "passed"
    failed = "failed"
    not_run = "not-run"
    blocked = "blocked"
    unknown = "unknown"


class VerificationDescriptor(Contract):
    """接入项目声明的验证方式；command 在 M1 中不会被执行。"""

    kind: Literal["automated", "manual", "unavailable"]
    description: str = Field(min_length=1)
    command: Optional[str] = None


class ProjectManifest(Contract):
    """接入项目配置，由 doctor 和 WorkService 分别读取。"""

    protocol_version: Literal["0.1"]
    project_id: str = Field(min_length=1, pattern=r"^[a-z0-9][a-z0-9._-]*$")
    # Relative paths are resolved against the manifest's project root.
    event_store: str = Field(min_length=1)
    capabilities: List[str] = Field(min_length=1)
    verification: VerificationDescriptor
    recording_policy: str = Field(min_length=1)
    plugins: Dict[str, Any] = Field(default_factory=dict)


class WorkRecord(Contract):
    """当前状态投影，不是独立持久化的事实来源。"""

    work_id: UUID
    project_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: str = Field(min_length=1)
    progress: str = ""
    verification_status: VerificationStatus = VerificationStatus.unknown
    verification_scope: str = ""
    unresolved: List[str] = Field(default_factory=list)
    evidence: List[str] = Field(default_factory=list)


class DevelopmentEvent(Contract):
    """事件信封；payload 具体语义由重放逻辑检查。"""

    event_id: UUID
    project_id: str = Field(min_length=1)
    work_id: UUID
    schema_version: Literal["0.1"]
    occurred_at: datetime
    source: str = Field(min_length=1)
    correlation_id: Optional[str] = None
    event_type: Literal["WorkOpened", "CheckpointRecorded", "WorkStatusChanged", "EvidenceAttached"]
    assertion_kind: Literal["fact", "human-judgment", "agent-inference"]
    payload: Dict[str, Any]
