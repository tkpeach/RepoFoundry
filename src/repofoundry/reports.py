"""将事件整理为离线 HTML；只呈现记录，不推断根因或验证真实性。"""
import json
from collections import Counter
from importlib.resources import files

from jinja2 import Environment, FileSystemLoader, select_autoescape

from repofoundry.store import project


def report_environment():
    return Environment(loader=FileSystemLoader(str(files("repofoundry").joinpath("templates"))),
                       autoescape=select_autoescape(["html", "xml"]))


def render_handoff(snapshot, *, embed_json=False):
    entry = snapshot["works"][0]
    return report_environment().get_template("handoff.html").render(
        snapshot=snapshot, work=entry["work"], checkpoint=entry["last_checkpoint"],
        embed_json=embed_json)


def render_pr_body(snapshot, *, command=None) -> str:
    """生成面向 Pull Request / 变更审阅的高信噪比 Markdown 简报。"""
    entry = snapshot["works"][0]
    work = entry["work"]
    checkpoint = entry.get("last_checkpoint")
    cp_payload = checkpoint.get("payload", {}) if checkpoint else {}

    criteria = work.get("verification_criteria") or "（未明确设定验收门禁）"
    progress = cp_payload.get("progress") or work.get("progress") or "（无阶段进度描述）"
    v_status = cp_payload.get("verification_status") or work.get("verification_status") or "unknown"
    v_scope = cp_payload.get("verification_scope") or work.get("verification_scope") or "全量核验"
    evidence_items = cp_payload.get("evidence") or work.get("evidence") or []
    unresolved_items = cp_payload.get("unresolved") or work.get("unresolved") or []

    evidence_text = "\n".join(f"- {ev.strip()}" for ev in evidence_items) if evidence_items else "- （尚未关联客观验证证据）"
    unresolved_text = "\n".join(f"- {item.strip()}" for item in unresolved_items) if unresolved_items else "- 无遗留阻碍事项，所有既定标准均已满足。"

    repro_cmd = command or "pytest"
    work_id = work.get("work_id")

    return f"""## 📌 Pull Request / 变更审阅简报

### 🎯 任务概述 (Overview)
- **Work ID**: `{work_id}`
- **目标**: {work.get("title", "")}
- **当前状态**: `{work.get("status", "open")}`
- **最新进度**: {progress}

### 📐 验收门禁与规格 (Acceptance Criteria)
> {criteria}

### 🔍 验证结论与客观凭据 (Verification & Evidence)
- **验证结论**: `{v_status}`
- **覆盖范围**: {v_scope}
- **存证记录**:
{evidence_text}

### ⚠️ 未解决事项与遗留风险 (Unresolved & Risks)
{unresolved_text}

### 🛠️ 审阅者本地复验指引 (Reviewer Repro)
```bash
# 切换至对应工作分支后执行核验：
repofoundry work resume {work_id}
{repro_cmd}
```
"""


def render_report(events, kind, work_id=None):
    if kind not in {"timeline", "review"}:
        raise ValueError("Report kind must be timeline or review")
    # 未过滤的同一 Work 事件顺序才能构造状态；报告入口按 Work 筛选完整流。
    works = list(project(events).values())
    counts = Counter(e.event_type for e in events)
    entries = [{"event": e, "payload": json.dumps(e.payload, ensure_ascii=False, indent=2), "raw": e.payload} for e in events]
    failures = [entry for entry in entries if entry["event"].event_type == "CheckpointRecorded" and entry["event"].payload.get("verification_status") == "failed"]
    evidence = [entry for entry in entries if entry["event"].event_type == "EvidenceAttached"]
    criteria = [entry for entry in entries if entry["event"].event_type == "VerificationCriteriaSet"]
    # 模板和 CSS 均打包到 Python 分发中；自动转义所有动态值。
    return report_environment().get_template("report.html").render(kind=kind, works=works, entries=entries,
        failures=failures, evidence=evidence, criteria=criteria, counts=counts, work_id=work_id)
