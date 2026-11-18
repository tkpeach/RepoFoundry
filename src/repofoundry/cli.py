"""RepoFoundry CLI for validating an integrating project's manifest and exporting schemas."""
import json
from pathlib import Path
from typing import Optional

import typer
import yaml
from pydantic import ValidationError

from repofoundry.models import DevelopmentEvent, ProjectManifest, WorkRecord

app = typer.Typer(no_args_is_help=True, help="Repository development infrastructure (M0).")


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
