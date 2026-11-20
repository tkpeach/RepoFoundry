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


def test_learning_example_discovers_shared_methods_without_local_copies(tmp_path):
    project = tmp_path / "learning"
    shutil.copytree(EXAMPLE, project)
    configured = json.loads(invoke(project, "plugins", "resolve-work"))
    assert configured["profiles"] == ["learning"]
    assert all(plugin["source"] == "framework" for plugin in configured["plugins"])
    active = [plugin["name"] for plugin in configured["plugins"]]
    assert set(active) == {
        "work-checkpoint", "profile-learning", "learning-synthesis", "verification-evidence",
        "minimal-reproduction", "baseline-comparison", "learning-participation", "learning-checkpoint",
    }
    for name in ("minimal-reproduction", "baseline-comparison", "learning-checkpoint"):
        assert active.index(name) > active.index("verification-evidence")
    (checkpoint,) = [plugin for plugin in configured["plugins"] if plugin["name"] == "learning-checkpoint"]
    assert Path(checkpoint["entry"]).with_name("checkpoint-template.md").is_file()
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
