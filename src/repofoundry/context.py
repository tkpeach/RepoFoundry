"""从事件流分别构建最近工作记录和可选的历史记录，不执行历史命令。"""
from uuid import UUID

from repofoundry.store import StoreError, project


def build_context(events, work_id=None, require_open=False, include_history=False):
    """当前工作投影和历史事件分开展示，并保留原事件的来源与断言类型。"""
    works = project(events)
    if work_id is None:
        selected = {key for key, value in works.items() if value.status != "closed"}
        history_events = events
    else:
        key = str(UUID(str(work_id)))
        if key not in works:
            raise StoreError("Work does not exist")
        if require_open and works[key].status != "open":
            raise StoreError("Cannot resume a closed work")
        selected = {key}
        history_events = [e for e in events if str(e.work_id) == key]

    result = []
    for key in sorted(selected):
        work_events = [e for e in events if str(e.work_id) == key]
        checkpoints = [e for e in work_events if e.event_type == "CheckpointRecorded"]
        result.append({
            "work": works[key].model_dump(mode="json"),
            "opened": work_events[0].model_dump(mode="json", exclude_unset=True),
            "last_checkpoint": checkpoints[-1].model_dump(mode="json", exclude_unset=True) if checkpoints else None,
        })

    # 历史记录与当前工作状态是不同视图；默认只返回数量，不隐瞒有记录可查询。
    failed = [e for e in history_events if e.event_type == "CheckpointRecorded"
              and e.payload.get("verification_status") == "failed"]
    evidence = [e for e in history_events if e.event_type == "EvidenceAttached"]
    criteria = [e for e in history_events if e.event_type == "VerificationCriteriaSet"]
    response = {
        "works": result,
        "history_available": {"failed_checkpoints": len(failed), "attached_evidence": len(evidence), "criteria_changes": len(criteria)},
        "history_included": include_history,
        "note": "Work state is recorded, not verified against the current repository. No historical commands were executed.",
    }
    if include_history:
        from repofoundry.history import page
        relevant = {e.event_id for e in failed + evidence + criteria}
        selected_history = [e for e in history_events if e.event_id in relevant]
        bounded = page(selected_history)
        if bounded["remaining"] or any("omitted" in row for row in bounded["events"]):
            response["history_included"] = False
            response["history_guidance"] = ("History exceeds the readable scope; use repofoundry history with "
                "--work when applicable and --offset to inspect batches, then use --event for complete oversized records. "
                "Judge relevance to the current question and verify references.")
        else:
            response["history"] = {
                "failed_checkpoints": [e.model_dump(mode="json", exclude_unset=True) for e in failed],
                "attached_evidence": [e.model_dump(mode="json", exclude_unset=True) for e in evidence],
                "criteria_changes": [e.model_dump(mode="json", exclude_unset=True) for e in criteria],
            }
    return response
