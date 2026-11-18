"""Draft contracts for integrating projects; persistence and lifecycle are deferred."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VerificationStatus(str, Enum):
    passed = "passed"
    failed = "failed"
    not_run = "not-run"
    blocked = "blocked"
    unknown = "unknown"


class VerificationDescriptor(Contract):
    kind: Literal["automated", "manual", "unavailable"]
    description: str = Field(min_length=1)
    command: Optional[str] = None


class ProjectManifest(Contract):
    protocol_version: Literal["0.1"]
    project_id: str = Field(min_length=1, pattern=r"^[a-z0-9][a-z0-9._-]*$")
    # Relative paths are resolved against the manifest's project root.
    event_store: str = Field(min_length=1)
    capabilities: List[str] = Field(min_length=1)
    verification: VerificationDescriptor
    recording_policy: str = Field(min_length=1)
    plugins: Dict[str, Any] = Field(default_factory=dict)


class WorkRecord(Contract):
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
