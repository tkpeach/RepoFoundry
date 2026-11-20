"""验证可复制示例中的真实 Manifest、插件组合及写前规则。"""
import json
from pathlib import Path
import shutil

from typer.testing import CliRunner

from repofoundry.cli import app


EXAMPLE = Path(__file__).resolve().parents[2] / "examples/learning-topic"


def invoke(project, *arguments):
    result = CliRunner().invoke(app, [*arguments, "--project", str(project)])
    assert result.exit_code == 0, result.output
    return result.stdout


def test_learning_example_discovers_optional_plugins_only_when_copied(tmp_path):
    project = tmp_path / "learning"
    shutil.copytree(EXAMPLE, project)
    initial = json.loads(invoke(project, "plugins", "resolve-work"))
    defaults = {"work-checkpoint", "profile-learning", "learning-synthesis", "verification-evidence"}
    assert initial["profiles"] == ["learning"]
    assert {plugin["name"] for plugin in initial["plugins"]} == defaults
    for plugin in (project / "optional-plugins").iterdir():
        shutil.copytree(plugin, project / ".foundation/plugins" / plugin.name)
    configured = json.loads(invoke(project, "plugins", "resolve-work"))
    active = [plugin["name"] for plugin in configured["plugins"]]
    assert set(active) == defaults | {"minimal-reproduction", "baseline-comparison"}
    for name in ("minimal-reproduction", "baseline-comparison"):
        assert active.index(name) > active.index("verification-evidence")
    assert not (project / ".foundation/events.sqlite3").exists()


def test_learning_example_adds_sourced_note_only_to_failed_checkpoint(tmp_path):
    project = tmp_path / "learning"
    shutil.copytree(EXAMPLE, project)
    work_id = invoke(project, "work", "open", "Study a mechanism").split()[-1]
    arguments = ("work", "checkpoint", work_id, "--scope", "Topic review", "--evidence", "notes/README.md")
    invoke(project, *arguments, "--progress", "Reading", "--verification", "not-run")
    invoke(project, *arguments, "--progress", "Found a discrepancy", "--verification", "failed")
    rows = [json.loads(line) for line in invoke(project, "events", "export").splitlines()]
    unchecked, failed = [row["payload"] for row in rows if row["event_type"] == "CheckpointRecorded"]
    assert "checkpoint_annotations" not in unchecked
    assert failed["verification_status"] == "failed"
    assert failed["evidence"] == ["notes/README.md"]
    assert failed["checkpoint_annotations"] == [{
        "source": "verification-evidence",
        "text": "Keep a reference to the failing input and outcome, and state what still needs checking.",
    }]
