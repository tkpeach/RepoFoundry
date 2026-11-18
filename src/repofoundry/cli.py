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
    typer.echo(f"Manifest valid: {project.project_id}\nProject root: {root}\nProtocol: {project.protocol_version}")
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
def work_checkpoint(work_id: str, progress: str = typer.Option(...), verification: str = typer.Option(...), scope: str = typer.Option(...), evidence: list[str] = typer.Option(...), unresolved: list[str] = typer.Option([]), path: Path = typer.Option(Path("."), "--project")):
    """Persist progress, verification scope, evidence and unresolved items."""
    from uuid import UUID
    try:
        s = service(path)
        # 这些值是调用方的记录，底座不会自行执行验证或核验证据。
        event = s.record(UUID(work_id), "CheckpointRecorded", {"status": "open", "progress": progress, "verification_status": verification, "verification_scope": scope, "evidence": evidence, "unresolved": unresolved})
        typer.echo(f"Checkpoint persisted: {event.event_id}")
    except Exception as exc:
        fail(exc)


@work_app.command("close")
def work_close(work_id: str, path: Path = typer.Option(Path("."), "--project")):
    """Close tracked work."""
    from uuid import UUID
    try:
        s = service(path)
        event = s.record(UUID(work_id), "WorkStatusChanged", {"status": "closed"})
        typer.echo(f"Work closed and persisted: {event.event_id}")
    except Exception as exc:
        fail(exc)


@events_app.command("export")
def events_export(path: Path = typer.Option(Path("."), "--project")):
    """Write this project's events to stdout in append order."""
    try:
        s = service(path)
        # 标准输出仅含 JSONL，便于重定向或传给其他工具。
        for event in s.store.events(s.manifest.project_id):
            typer.echo(event.model_dump_json())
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
