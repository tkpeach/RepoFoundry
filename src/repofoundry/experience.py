"""把用户整理的经验及显式选择的事件出处写成可移交的记录。"""
from typing import Annotated, List, Literal
from uuid import UUID

from pydantic import Field, StrictStr, field_validator

from repofoundry.history import read_events
from repofoundry.models import AssertionKind, Contract, EventType
from repofoundry.reports import report_environment


NonBlankText = Annotated[StrictStr, Field(min_length=1, pattern=r"\S")]


class EventReference(Contract):
    event_id: UUID
    work_id: UUID
    event_type: EventType
    assertion_kind: AssertionKind


class Experience(Contract):
    format_version: Literal["1"]
    source_project: NonBlankText
    title: NonBlankText
    summary: NonBlankText
    summary_kind: AssertionKind
    unresolved: List[NonBlankText] = Field(default_factory=list)
    references: List[EventReference] = Field(min_length=1)

    @field_validator("references")
    @classmethod
    def unique_events(cls, references):
        if len({reference.event_id for reference in references}) != len(references):
            raise ValueError("Experience event IDs must be unique")
        return references


def build_experience(store, event_ids, *, source, title, summary, kind, unresolved):
    requested = set(event_ids)
    if not requested or len(requested) != len(event_ids):
        raise ValueError("Choose at least one event and list each event ID once")
    references = [
        EventReference(event_id=event.event_id, work_id=event.work_id,
                       event_type=event.event_type, assertion_kind=event.assertion_kind)
        for event in read_events(store) if event.event_id in requested
    ]
    missing = requested - {reference.event_id for reference in references}
    if missing:
        raise ValueError("Events not found in the source project: " + ", ".join(sorted(map(str, missing))))
    return Experience(format_version="1", source_project=source, title=title,
                      summary=summary, summary_kind=kind, unresolved=unresolved, references=references)


def render_experience(experience: Experience) -> str:
    return report_environment().get_template("experience.html").render(experience=experience)
