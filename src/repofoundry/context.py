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


def format_agent_context(context_dict: dict) -> str:
    """将上下文数据转换为面向 AI Agent 的紧凑、高信噪比文本，显著减少 Token 消耗并聚焦 L1/L0 事实。"""
    works = context_dict.get("works", [])
    if not works:
        return "No unfinished work items found. Use `repofoundry work open <TITLE>` to start."

    lines = ["=== REPOFOUNDRY AGENT CONTEXT ==="]
    for item in works:
        w = item["work"]
        wid = w["work_id"]
        title = w["title"]
        status = w["status"]
        criteria = w.get("verification_criteria") or "(None defined - run `work criteria` first)"
        v_status = w.get("verification_status") or "unknown"
        v_scope = w.get("verification_scope") or ""
        progress = w.get("progress") or "(No progress recorded yet)"
        unresolved = w.get("unresolved") or []
        evidence = w.get("evidence") or []

        lines.append(f"Work ID: {wid}")
        lines.append(f"Title: {title} [Status: {status}]")
        lines.append(f"L1 Acceptance Criteria: {criteria}")
        lines.append(f"Latest Verification: {v_status} ({v_scope})")
        lines.append(f"Progress: {progress}")

        machine_facts = [ev for ev in evidence if "[Machine Fact]" in ev]
        git_inspections = [ev for ev in evidence if "[Git inspection" in ev]

        if machine_facts:
            fact_lines = machine_facts[-1].splitlines()
            header = fact_lines[0] if fact_lines else "[Machine Fact]"
            exit_code_line = fact_lines[1] if len(fact_lines) > 1 else ""
            lines.append(f"Latest Fact: {header} | {exit_code_line}")
        elif evidence:
            first_line = evidence[-1].splitlines()[0] if evidence[-1].splitlines() else ""
            lines.append(f"Latest Evidence: {first_line}")

        if git_inspections:
            lines.append(f"Latest Git: {git_inspections[-1].strip()}")

        if unresolved:
            lines.append("Unresolved Items (Action required):")
            for u in unresolved:
                lines.append(f"  * {u}")
        else:
            lines.append("Unresolved Items: None")

        hist_avail = context_dict.get("history_available", {})
        failed_count = hist_avail.get("failed_checkpoints", 0)
        if failed_count:
            lines.append(f"History Note: {failed_count} past failure checkpoint(s) recorded in project history.")

        lines.append("---------------------------------")

    lines.append("Directives for Agent:")
    lines.append("1. Satisfy L1 Criteria before completing task.")
    lines.append("2. Run tests and record machine fact via `work run-check`.")
    lines.append("3. Do not weaken test assertions to force green.")
    return "\n".join(lines)
