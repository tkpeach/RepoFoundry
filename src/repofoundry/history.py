"""对既有事件进行可复现的只读筛选，保持追加顺序。"""
from uuid import UUID

from repofoundry.store import StoreError

EVENT_TYPES = {"WorkOpened", "CheckpointRecorded", "WorkStatusChanged", "EvidenceAttached", "VerificationCriteriaSet"}
ASSERTION_KINDS = {"fact", "human-judgment", "agent-inference"}
PAGE_EVENTS = 50
PAGE_BYTES = 32768


def page(events, offset=0):
    """按追加顺序分页；超大事件只返回标识，供调用方显式读取。"""
    import json

    if offset < 0 or (offset and offset >= len(events)):
        raise StoreError("Offset is outside the matching results")
    rows = []
    size = 0
    for event in events[offset:offset + PAGE_EVENTS]:
        row = event.model_dump(mode="json", exclude_unset=True)
        length = len(json.dumps(row, ensure_ascii=False).encode("utf-8"))
        if length > PAGE_BYTES:
            row = {"event_id": str(event.event_id), "work_id": str(event.work_id),
                   "event_type": event.event_type, "omitted": "oversized; use --event to read the complete event"}
            length = len(json.dumps(row, ensure_ascii=False).encode("utf-8"))
        if rows and size + length > PAGE_BYTES:
            break
        rows.append(row)
        size += length
    next_offset = offset + len(rows)
    return {"total": len(events), "offset": offset, "returned": len(rows),
            "remaining": len(events) - next_offset,
            "next_offset": next_offset if next_offset < len(events) else None,
            "order": "append", "events": rows,
            "guidance": "Inspect all relevant batches for the current question; judge relevance and verify complete events and references. No semantic ranking is performed."}


def query(events, work_id=None, event_type=None, assertion_kind=None):
    """仅筛选，不执行事件内容；未知筛选条件视为调用错误。"""
    if work_id is not None:
        work_id = UUID(str(work_id))
        if not any(e.work_id == work_id for e in events):
            raise StoreError("Work does not exist")
    if event_type is not None and event_type not in EVENT_TYPES:
        raise StoreError("Unknown event type")
    if assertion_kind is not None and assertion_kind not in ASSERTION_KINDS:
        raise StoreError("Unknown assertion kind")
    return [e for e in events if (work_id is None or e.work_id == work_id)
            and (event_type is None or e.event_type == event_type)
            and (assertion_kind is None or e.assertion_kind == assertion_kind)]


def read_events(store):
    """只读打开现有数据库；查询不创建文件、不改变事件。"""
    import sqlite3

    uri = store.path.resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    try:
        events = store._events(db)
        store._check_legacy(events)
        return events
    finally:
        db.close()
