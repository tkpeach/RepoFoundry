"""接入契约和事件数据模型。

Manifest 指定存储位置；DevelopmentEvent 是存储的原始记录；
WorkRecord 是重放事件后的状态。CLI 同时从这些模型生成 JSON Schema。
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    # 三种验证方式都需要非空白说明；自动化入口不一定是本地命令。
    description: str = Field(min_length=1, pattern=r"\S")
    command: Optional[str] = None


class ProjectProfile(str, Enum):
    learning = "learning"
    delivery = "delivery"
    experimental = "experimental"


class ProjectManifest(Contract):
    """接入项目配置，由 doctor 和 WorkService 分别读取。"""

    protocol_version: Literal["0.1"]
    # 仅为读取旧配置保留；不参与身份识别或数据隔离。
    project_id: Optional[str] = None
    # Relative paths are resolved against the manifest's project root.
    event_store: str = Field(min_length=1)
    capabilities: List[str] = Field(min_length=1)
    verification: VerificationDescriptor
    recording_policy: str = Field(min_length=1)
    plugins: Dict[str, Any] = Field(default_factory=dict)
    project_plugins_dir: str = Field(default=".foundation/plugins", min_length=1, pattern=r"\S")
    profiles: List[ProjectProfile] = Field(default_factory=list, json_schema_extra={"uniqueItems": True})

    @field_validator("profiles")
    @classmethod
    def validate_profiles(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Project profiles must be unique")
        return values


class WorkRecord(Contract):
    """当前状态投影，不是独立持久化的事实来源。"""

    work_id: UUID
    title: str = Field(min_length=1)
    status: str = Field(min_length=1)
    verification_criteria: Optional[str] = None
    verification_criteria_event_id: Optional[UUID] = None
    close_reason: Optional[str] = None
    progress: str = ""
    verification_status: VerificationStatus = VerificationStatus.unknown
    verification_scope: str = ""
    unresolved: List[str] = Field(default_factory=list)
    evidence: List[str] = Field(default_factory=list)


EventType = Literal["WorkOpened", "CheckpointRecorded", "WorkStatusChanged", "EvidenceAttached", "VerificationCriteriaSet"]
AssertionKind = Literal["fact", "human-judgment", "agent-inference"]


class DevelopmentEvent(Contract):
    """事件信封；payload 具体语义由重放逻辑检查。"""

    event_id: UUID
    # 旧事件字段；新事件不填写，导入导出时保留原值。
    project_id: Optional[str] = None
    work_id: UUID
    schema_version: Literal["0.1"]
    occurred_at: datetime
    source: str = Field(min_length=1)
    correlation_id: Optional[str] = None
    event_type: EventType
    assertion_kind: AssertionKind
    payload: Dict[str, Any]
