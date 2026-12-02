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
