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

app = typer.Typer(no_args_is_help=True, help="Repository development infrastructure.")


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
def schema_command(contract: str = typer.Argument(..., help="project, work, or event")) -> None:
    """Print a JSON Schema to stdout."""
    models = {"project": ProjectManifest, "work": WorkRecord, "event": DevelopmentEvent}
    if contract not in models:
        typer.echo("Unknown contract; choose project, work, or event.", err=True)
        raise typer.Exit(code=1)
    typer.echo(json.dumps(models[contract].model_json_schema(), ensure_ascii=False, indent=2))


# 子命令按 Work 生命周期和事件交换分组，不表示 Agent Loop。
work_app = typer.Typer(no_args_is_help=True, help="Record and inspect tracked work.")
events_app = typer.Typer(no_args_is_help=True, help="Import and export project events as JSONL.")
app.add_typer(work_app, name="work")
app.add_typer(events_app, name="events")


def service(path: Path):
    """根据 --project 创建以接入项目为作用域的服务。"""
    from repofoundry.work import WorkService
    return WorkService(path)


def fail(exc):
    """将命令失败呈现给调用方，并返回非零退出码。"""
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code=1)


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
def work_checkpoint(work_id: str, progress: str = typer.Option(...), verification: str = typer.Option(...), scope: str = typer.Option(...), evidence: list[str] = typer.Option([]), unresolved: list[str] = typer.Option([]), path: Path = typer.Option(Path("."), "--project"), capture_git: bool = typer.Option(False, "--capture-git")):
    """Persist progress, verification scope, evidence and unresolved items."""
    from uuid import UUID
    try:
        s = service(path)
        # Git 采集是可选的附加证据；失败时不写入事件。
        if capture_git:
            from repofoundry.git_evidence import capture_git as capture
            evidence = list(evidence) + [capture(s.root)]
        # 用户声明和采集到的 Git 状态均不代表验证工具结果。
        event = s.record(UUID(work_id), "CheckpointRecorded", {"status": "open", "progress": progress, "verification_status": verification, "verification_scope": scope, "evidence": evidence, "unresolved": unresolved})
        typer.echo(f"Checkpoint persisted: {event.event_id}")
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
    except Exception as exc:
        fail(exc)


@app.command("codex-entry")
def codex_entry():
    """Print a suggested AGENTS.md entry without modifying project files."""
    typer.echo("""## RepoFoundry

For tracked development work, use `repofoundry work status` and
`repofoundry context` to find unfinished work. Open a work item when needed.
Record work-specific verification criteria with `repofoundry work criteria`.
Before ending a session, record progress with `repofoundry work checkpoint`;
include the verification status and scope, evidence, and unresolved items.
Use `repofoundry work resume WORK_ID` to restore a work context and
`repofoundry work handoff WORK_ID` to prepare a handoff. Closing requires a
reason and a passed record for the current criteria. These instructions are
advisory; project code and verification tools remain the sources of truth.""")


@app.command("context")
def context_command(path: Path = typer.Option(Path("."), "--project"), history: bool = typer.Option(False, "--history", help="Include historical failures and evidence.")):
    """Show recorded context for unfinished work in this project."""
    try:
        typer.echo(json.dumps(service(path).context(include_history=history), ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("resume")
def work_resume(work_id: str, path: Path = typer.Option(Path("."), "--project"), history: bool = typer.Option(False, "--history", help="Include this work item's history.")):
    """Show the saved context of an unfinished work item."""
    try:
        typer.echo(json.dumps(service(path).context(work_id, require_open=True, include_history=history), ensure_ascii=False, indent=2))
    except Exception as exc:
        fail(exc)


@work_app.command("handoff")
def work_handoff(work_id: str, path: Path = typer.Option(Path("."), "--project"), history: bool = typer.Option(False, "--history", help="Include this work item's history.")):
    """Generate a handoff snapshot from recorded work events."""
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
        event = service(path).record(UUID(work_id), "VerificationCriteriaSet", {"criteria": text, "reason": reason})
        typer.echo(f"Verification criteria persisted: {event.event_id}")
    except Exception as exc:
        fail(exc)
