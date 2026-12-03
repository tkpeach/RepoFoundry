"""RepoFoundry 的命令行适配层。

解析命令和参数、调用服务、输出结果；Work 的状态规则及事务由服务和存储层负责。
doctor 只验证配置，schema 只导出模型，不调用 Work 服务。
"""
import json
from pathlib import Path
from typing import Optional

import typer
import yaml
from pydantic import ValidationError

from repofoundry.models import DevelopmentEvent, ProjectManifest, WorkRecord

app = typer.Typer(
    no_args_is_help=True,
    help="Record, resume, and hand off project work with your existing agent and verification tools.",
)


@app.command()
def doctor(path: Optional[Path] = typer.Argument(None, help="Integrating project root or .foundation/project.yaml.")) -> None:
    """Validate an integrating project's manifest without executing its commands."""
    target = path if path is not None else Path.cwd()
    manifest = target / ".foundation" / "project.yaml" if target.is_dir() else target
    try:
        with manifest.open(encoding="utf-8") as stream:
            data = yaml.safe_load(stream)
        project = ProjectManifest.model_validate(data)
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
        typer.echo(f"Manifest invalid or unreadable: {exc}", err=True)
        raise typer.Exit(code=1)
    root = manifest.parent.parent.resolve()
    missing = {"work", "checkpoint"} - set(project.capabilities)
    if missing:
        typer.echo(f"Missing required capabilities: {', '.join(sorted(missing))}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"Manifest valid\nProject root: {root}\nProtocol: {project.protocol_version}")
    typer.echo("Diagnostic only: capabilities, event storage, agent entry and verification were not executed or checked.")


@app.command("schema")
def schema_command(contract: str = typer.Argument(..., help="project, work, event, or experience")) -> None:
    """Print a JSON Schema to stdout."""
    from repofoundry.experience import Experience
    models = {"project": ProjectManifest, "work": WorkRecord, "event": DevelopmentEvent, "experience": Experience}
    if contract not in models:
        typer.echo("Unknown contract; choose project, work, event, or experience.", err=True)
        raise typer.Exit(code=1)
    typer.echo(json.dumps(models[contract].model_json_schema(), ensure_ascii=False, indent=2))


# 子命令按 Work 生命周期和事件交换分组，不表示 Agent Loop。
work_app = typer.Typer(no_args_is_help=True, help="Record and inspect tracked work.")
events_app = typer.Typer(no_args_is_help=True, help="Import and export project events as JSONL.")
plugins_app = typer.Typer(no_args_is_help=True, help="Inspect plugin files and resolve framework capabilities.")
experience_app = typer.Typer(no_args_is_help=True, help="Export curated cross-project experiences.")
app.add_typer(work_app, name="work")
app.add_typer(events_app, name="events")
app.add_typer(plugins_app, name="plugins")
app.add_typer(experience_app, name="experience")


def service(path: Path):
    """根据 --project 创建以接入项目为作用域的服务。"""
    from repofoundry.framework import resolve_work
    root = path.resolve()
    return resolve_work(root).create_service(root)


def fail(exc):
    """将命令失败呈现给调用方，并返回非零退出码。"""
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code=1)


def report_observer_failures(s):
    for failure in s.observer_failures:
        typer.echo(f"Observer failed after persistence: {failure['source']} · {failure['event_id']} · {failure['error']}", err=True)


@plugins_app.command("inspect-project")
def inspect_project_plugins(path: Path = typer.Option(Path("."), "--project")):
    """Inspect project plugin entries without applying or executing them."""
    from repofoundry.plugin_catalog import discover_project_plugins
    from repofoundry.work import read_project_manifest
    try:
        root = path.resolve()
        plugins = discover_project_plugins(root, read_project_manifest(root))
        typer.echo(json.dumps({"status": "inspected_not_applied", "scope": "project",
                               "unverified": ["framework plugins", "capability dependencies", "plugin composition"],
                               "plugins": [plugin.summary() for plugin in plugins]}, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@plugins_app.command("resolve-work")
def resolve_work_plugin(path: Path = typer.Option(Path("."), "--project")):
    """Explain the Work provider and resolved plugin composition."""
    from repofoundry.framework import WORK_MATCH_REASON, resolve_work
    try:
        resolution = resolve_work(path.resolve())
        plugin_summaries = []
        for plugin in resolution.plugins:
            summary = plugin.summary()
            if plugin.name in resolution.profile_matches:
                summary["matched_profiles"] = resolution.profile_matches[plugin.name]
            plugin_summaries.append(summary)
        result = {
            **resolution.provider.summary(),
            "match_reason": WORK_MATCH_REASON,
            "plugins": plugin_summaries,
        }
        if resolution.manifest.profiles:
            result["profiles"] = resolution.manifest.profiles
        typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@plugins_app.command("prepare")
def prepare_plugin(name: str, output: Path = typer.Option(..., "--output"),
                   path: Path = typer.Option(Path("."), "--project")):
    """Copy one project PLUGIN.md to a review location."""
    from repofoundry.plugin_catalog import prepare_project_plugin
    from repofoundry.work import read_project_manifest
    try:
        root = path.resolve()
        prepare_project_plugin(root, read_project_manifest(root), name, output)
        typer.echo(f"Plugin candidate prepared: {output}")
    except Exception as exc:
        fail(exc)


@work_app.command("open")
def work_open(title: str, path: Path = typer.Option(Path("."), "--project")):
    """Open a tracked work item."""
    from uuid import uuid4
    try:
        s = service(path)
        # Work ID 供后续命令引用；record 成功后才向调用方输出。
        wid = uuid4()
        s.record(wid, "WorkOpened", {"title": title})
        typer.echo(f"Work opened and persisted: {wid}")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@work_app.command("status")
def work_status(path: Path = typer.Option(Path("."), "--project"), all: bool = typer.Option(False, "--all")):
    """List unfinished work, or all work with --all."""
    try:
        works = service(path).status()
        # 默认只显示未关闭工作；--all 可观察完整的当前投影。
        rows = [w.model_dump(mode="json") for w in works.values() if all or w.status != "closed"]
        typer.echo(json.dumps(rows, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("checkpoint")
def work_checkpoint(
    work_id: str,
    progress: str = typer.Option(...),
    verification: str = typer.Option(...),
    scope: str = typer.Option(...),
    evidence: list[str] = typer.Option([]),
    unresolved: list[str] = typer.Option([]),
    path: Path = typer.Option(Path("."), "--project"),
    capture_git: bool = typer.Option(False, "--capture-git"),
    kind: str = typer.Option("human-judgment", "--kind", help="Assertion kind: fact, human-judgment, or agent-inference."),
):
    """Persist progress, verification scope, evidence and unresolved items."""
    from uuid import UUID
    try:
        s = service(path)
        # Git 采集是可选的附加证据；失败时不写入事件。
        if capture_git:
            from repofoundry.git_evidence import capture_git as capture
            evidence = list(evidence) + [capture(s.root)]
        # 用户声明和采集到的 Git 状态均不代表验证工具结果。
        event = s.record(UUID(work_id), "CheckpointRecorded", {"status": "open", "progress": progress, "verification_status": verification, "verification_scope": scope, "evidence": evidence, "unresolved": unresolved}, assertion_kind=kind)
        typer.echo(f"Checkpoint persisted: {event.event_id}")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@work_app.command("run-check")
def work_run_check(
    work_id: str,
    command: Optional[str] = typer.Option(None, "-c", "--command", help="Custom verification command to run (defaults to manifest command)."),
    progress: str = typer.Option("Automated verification run", "-p", "--progress", help="Progress description."),
    scope: str = typer.Option("Automated test suite", "-s", "--scope", help="Verification scope."),
    path: Path = typer.Option(Path("."), "--project"),
    capture_git: bool = typer.Option(True, "--capture-git/--no-capture-git", help="Capture Git status with test/code change statistics."),
    timeout: int = typer.Option(300, "--timeout", help="Execution timeout in seconds."),
):
    """Execute project verification command and record machine fact checkpoint."""
    import subprocess
    import time
    from uuid import UUID
    try:
        s = service(path)
        cmd = command or s.manifest.verification.command
        if not cmd or not cmd.strip():
            desc = s.manifest.verification.description
            raise ValueError(
                f"No local verification command found in manifest (descriptor: {desc}). "
                "Specify a command via --command '<cmd>'."
            )

        start_time = time.monotonic()
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(s.root),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        duration = time.monotonic() - start_time
        exit_code = proc.returncode
        passed = (exit_code == 0)
        v_status = "passed" if passed else "failed"

        max_output_len = 8000
        combined_output = (proc.stdout or "") + ("\nSTDERR:\n" + proc.stderr if proc.stderr else "")
        if len(combined_output) > max_output_len:
            combined_output = combined_output[:max_output_len] + f"\n... (truncated, total {len(combined_output)} chars)"

        fact_evidence = (
            f"[Machine Fact] Command: {cmd}\n"
            f"Exit Code: {exit_code} (Duration: {duration:.2f}s)\n"
            f"Output Summary:\n{combined_output.strip()}"
        )

        evidence_list = [fact_evidence]
        if capture_git:
            from repofoundry.git_evidence import capture_git as capture
            evidence_list.append(capture(s.root))

        event = s.record(
            UUID(work_id),
            "CheckpointRecorded",
            {
                "status": "open",
                "progress": progress,
                "verification_status": v_status,
                "verification_scope": scope,
                "evidence": evidence_list,
                "unresolved": [] if passed else ["Automated test execution failed; inspect machine fact log."],
            },
            source="verifier",
            assertion_kind="fact",
        )

        status_symbol = "✓" if passed else "✗"
        status_label = "PASSED" if passed else "FAILED"
        typer.echo(f"{status_symbol} Verification {status_label} (exit code {exit_code} in {duration:.2f}s)")
        typer.echo(f"Checkpoint persisted: {event.event_id} (kind: fact)")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@work_app.command("close")
def work_close(work_id: str, reason: str = typer.Option(..., "--reason", help="Reason for closing."), path: Path = typer.Option(Path("."), "--project")):
    """Close tracked work."""
    from uuid import UUID
    try:
        s = service(path)
        event = s.record(UUID(work_id), "WorkStatusChanged", {"status": "closed", "reason": reason})
        typer.echo(f"Work closed and persisted: {event.event_id}")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@events_app.command("export")
def events_export(path: Path = typer.Option(Path("."), "--project")):
    """Write this project's events to stdout in append order."""
    try:
        s = service(path)
        # 标准输出仅含 JSONL，便于重定向或传给其他工具。
        for event in s.store.events():
            typer.echo(event.model_dump_json(exclude_unset=True))
    except Exception as exc:
        fail(exc)


@events_app.command("import")
def events_import(file: Path, path: Path = typer.Option(Path("."), "--project")):
    """Atomically import a JSONL event stream."""
    try:
        s = service(path)
        with file.open(encoding="utf-8") as f:
            count = s.import_events(f)
        typer.echo(f"Events persisted: {count}")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@app.command("codex-entry")
def codex_entry():
    """Print a suggested AGENTS.md entry without modifying project files."""
    typer.echo("""## RepoFoundry

RepoFoundry provides project guidance and saved work records for your existing
agent workflow. Use it for work that needs follow-up, verification, or handoff.
Run the project's verification separately and record the observed result.

Use `repofoundry plugins resolve-work` to find applicable plugins. Read the
reported `entry` files relevant to the current task.
For tracked development work, use `repofoundry work status` and
`repofoundry context` to find unfinished work. Open a work item when needed.
Record work-specific verification criteria with `repofoundry work criteria`.
Before ending a session, record progress with `repofoundry work checkpoint`;
include the verification status and scope, evidence, and unresolved items.
Use `repofoundry work resume WORK_ID` to read saved context,
`repofoundry report handoff --work WORK_ID --output handoff.html` for an HTML
handoff, or `repofoundry work handoff WORK_ID` for JSON evidence. Closing requires a
reason and a passed record for the current criteria. These instructions are
advisory; project code and verification tools remain the sources of truth.
For large history results, inspect batches with `repofoundry history --offset N`;
judge relevance to the current question and inspect full events and references
before drawing conclusions. RepoFoundry does not rank semantic relevance.""")


@app.command("context")
def context_command(
    path: Path = typer.Option(Path("."), "--project"),
    history: bool = typer.Option(False, "--history", help="Include historical failures and evidence."),
    for_agent: bool = typer.Option(False, "--for-agent", help="Render a token-efficient, high-signal summary for AI agents."),
):
    """Show recorded context for unfinished work in this project."""
    from repofoundry.context import format_agent_context
    try:
        data = service(path).context(include_history=history)
        if for_agent:
            typer.echo(format_agent_context(data))
        else:
            typer.echo(json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("resume")
def work_resume(
    work_id: str,
    path: Path = typer.Option(Path("."), "--project"),
    history: bool = typer.Option(False, "--history", help="Include this work item's history."),
    for_agent: bool = typer.Option(False, "--for-agent", help="Render a token-efficient, high-signal summary for AI agents."),
):
    """Show the saved context of an unfinished work item."""
    from repofoundry.context import format_agent_context
    try:
        data = service(path).context(work_id, require_open=True, include_history=history)
        if for_agent:
            typer.echo(format_agent_context(data))
        else:
            typer.echo(json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("verify-closed")
def work_verify_closed(
    work_id: Optional[str] = typer.Argument(None, help="Optional Work ID to verify. If omitted, checks all work items."),
    path: Path = typer.Option(Path("."), "--project"),
    require_fact: bool = typer.Option(False, "--require-fact", help="Require at least one [Machine Fact] evidence item."),
):
    """Verify that work items are safely and properly closed (ideal for CI pipelines)."""
    from uuid import UUID
    from repofoundry.models import VerificationStatus
    try:
        s = service(path)
        works = s.status()

        if work_id is not None:
            key = str(UUID(work_id))
            if key not in works:
                raise ValueError(f"Work item {work_id} does not exist.")
            target_works = [works[key]]
        else:
            if not works:
                typer.echo("No tracked work items found in project.")
                return
            target_works = list(works.values())

        # Check for unclosed works
        open_works = [w for w in target_works if w.status != "closed"]
        if open_works:
            lines = [f"CI Gate FAILED: {len(open_works)} work item(s) are not closed:"]
            for w in open_works:
                lines.append(f"  - Work {w.work_id} ('{w.title}') [Status: {w.status}, Verification: {w.verification_status}]")
                if w.unresolved:
                    lines.append(f"    Unresolved: {', '.join(w.unresolved)}")
            raise ValueError("\n".join(lines))

        # For closed works, check quality gates
        for w in target_works:
            if w.verification_status != VerificationStatus.passed:
                raise ValueError(f"CI Gate FAILED: Closed work {w.work_id} ('{w.title}') does not have passed verification status (was: {w.verification_status}).")
            if require_fact:
                has_fact = any("[Machine Fact]" in ev for ev in w.evidence)
                if not has_fact:
                    raise ValueError(f"CI Gate FAILED: Closed work {w.work_id} lacks required [Machine Fact] verification evidence.")

        typer.echo(f"✓ CI Gate PASSED: {len(target_works)} work item(s) properly verified and closed.")
        for w in target_works:
            typer.echo(f"  * Work {w.work_id}: {w.title} (Reason: {w.close_reason})")
    except Exception as exc:
        fail(exc)


@work_app.command("handoff")
def work_handoff(work_id: str, path: Path = typer.Option(Path("."), "--project"), history: bool = typer.Option(False, "--history", help="Include this work item's history.")):
    """Print the evidence snapshot for a work handoff as JSON."""
    try:
        typer.echo(json.dumps(service(path).context(work_id, include_history=history), ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("evidence")
def work_evidence(work_id: str, text: str = typer.Option(..., "--text"), kind: str = typer.Option("human-judgment", "--kind"), path: Path = typer.Option(Path("."), "--project")):
    """Attach a decision, constraint, failure note or evidence reference."""
    from uuid import UUID
    try:
        s = service(path)
        event = s.record(UUID(work_id), "EvidenceAttached", {"evidence": text}, assertion_kind=kind)
        typer.echo(f"Evidence persisted: {event.event_id}")
    except Exception as exc:
        fail(exc)


@work_app.command("criteria")
def work_criteria(work_id: str, text: str = typer.Option(..., "--text", help="Work-specific verification criteria."), reason: str = typer.Option(..., "--reason", help="Reason for setting or changing the criteria."), path: Path = typer.Option(Path("."), "--project")):
    """Record or change work-specific verification criteria."""
    from uuid import UUID
    try:
        s = service(path)
        event = s.record(UUID(work_id), "VerificationCriteriaSet", {"criteria": text, "reason": reason})
        typer.echo(f"Verification criteria persisted: {event.event_id}")
        report_observer_failures(s)
    except Exception as exc:
        fail(exc)


@app.command("history")
def history_command(path: Path = typer.Option(Path("."), "--project"), work_id: Optional[str] = typer.Option(None, "--work"), event_type: Optional[str] = typer.Option(None, "--type"), kind: Optional[str] = typer.Option(None, "--kind"), offset: int = typer.Option(0, "--offset"), event_id: Optional[str] = typer.Option(None, "--event")):
    """Query recorded events in append order as JSON."""
    from repofoundry.history import page, query, read_events
    try:
        events = query(read_events(service(path).store), work_id, event_type, kind)
        if event_id is not None:
            from uuid import UUID
            if offset:
                raise ValueError("--event cannot be combined with --offset")
            target = UUID(event_id)
            events = [e for e in events if e.event_id == target]
            if not events:
                raise ValueError("Event does not exist in the selected results")
            result = [e.model_dump(mode="json", exclude_unset=True) for e in events]
        else:
            result = page(events, offset)
            if not offset and not result["remaining"] and not any("omitted" in row for row in result["events"]):
                result = result["events"]
        typer.echo(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


report_app = typer.Typer(no_args_is_help=True, help="Generate offline HTML reports.")
app.add_typer(report_app, name="report")


def write_report(output: Path, html: str):
    with output.open("x", encoding="utf-8") as stream:
        stream.write(html)
    typer.echo(f"Report generated: {output}")


def generate_report(kind: str, output: Path, path: Path, work_id: Optional[str]):
    """先完成只读查询和渲染，再以独占方式创建报告，保护已有文件。"""
    from repofoundry.history import page, query, read_events
    from repofoundry.reports import render_report
    try:
        events = query(read_events(service(path).store), work_id=work_id)
        bounded = page(events)
        if bounded["remaining"] or any("omitted" in row for row in bounded["events"]):
            raise ValueError("Report exceeds the readable scope; use history batches to inspect events, narrow with --work, or inspect oversized events with history --event")
        write_report(output, render_report(events, kind, work_id=work_id))
    except Exception as exc:
        fail(exc)


@report_app.command("timeline")
def report_timeline(output: Path = typer.Option(..., "--output"), path: Path = typer.Option(Path("."), "--project"), work_id: Optional[str] = typer.Option(None, "--work")):
    """Generate an offline development timeline."""
    generate_report("timeline", output, path, work_id)


@report_app.command("review")
def report_review(output: Path = typer.Option(..., "--output"), path: Path = typer.Option(Path("."), "--project"), work_id: Optional[str] = typer.Option(None, "--work")):
    """Generate an evidence-linked technical review."""
    generate_report("review", output, path, work_id)


@report_app.command("handoff")
def report_handoff(
    output: Path = typer.Option(..., "--output"),
    work_id: str = typer.Option(..., "--work"),
    path: Path = typer.Option(Path("."), "--project"),
    history: bool = typer.Option(False, "--history", help="Include this work item's history."),
    embed_json: bool = typer.Option(False, "--embed-json", help="Attach the JSON evidence snapshot to the report."),
):
    """Generate an offline work handoff, with optional JSON evidence."""
    from repofoundry.reports import render_handoff
    try:
        snapshot = service(path).context(work_id, include_history=history, read_only=True)
        write_report(output, render_handoff(snapshot, embed_json=embed_json))
    except Exception as exc:
        fail(exc)


@report_app.command("pr-body")
def report_pr_body(
    work_id: str = typer.Option(..., "--work"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="File to write PR body. If omitted, prints to stdout."),
    path: Path = typer.Option(Path("."), "--project"),
    history: bool = typer.Option(False, "--history", help="Include this work item's history."),
):
    """Generate a Markdown Pull Request description from work records."""
    from repofoundry.reports import render_pr_body
    try:
        s = service(path)
        snapshot = s.context(work_id, include_history=history, read_only=True)
        content = render_pr_body(snapshot, command=s.manifest.verification.command)
        if output is not None:
            write_report(output, content)
        else:
            typer.echo(content)
    except Exception as exc:
        fail(exc)


@experience_app.command("export")
def export_experience(
    source: str = typer.Option(..., "--source", help="Display name of the source project."),
    title: str = typer.Option(..., "--title"),
    summary: str = typer.Option(..., "--summary"),
    event_ids: list[str] = typer.Option(..., "--event", help="Source event ID; repeat to select multiple."),
    output: Path = typer.Option(..., "--output"),
    kind: str = typer.Option("human-judgment", "--kind"),
    unresolved: list[str] = typer.Option([], "--unresolved"),
    path: Path = typer.Option(Path("."), "--project"),
):
    """Export a curated summary and explicitly selected event references as JSON."""
    from uuid import UUID
    from repofoundry.experience import build_experience
    try:
        event_ids = [UUID(value) for value in event_ids]
        experience = build_experience(service(path).store, event_ids, source=source,
                                      title=title, summary=summary, kind=kind, unresolved=unresolved)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(experience.model_dump_json(indent=2) + "\n")
        typer.echo(f"Experience exported: {output}")
    except Exception as exc:
        fail(exc)


@report_app.command("experience")
def report_experience(file: Path, output: Path = typer.Option(..., "--output")):
    """Render a shared experience JSON file as offline HTML."""
    from repofoundry.experience import Experience, render_experience
    try:
        experience = Experience.model_validate_json(file.read_bytes())
        write_report(output, render_experience(experience))
    except Exception as exc:
        fail(exc)
