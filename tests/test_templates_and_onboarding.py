from pathlib import Path
from typer.testing import CliRunner
from repofoundry.cli import app
from repofoundry.plugin_catalog import read_plugin_entry

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_manifest_templates_are_valid():
    manifests_dir = ROOT / "examples/templates/manifests"
    assert manifests_dir.is_dir()
    manifest_files = list(manifests_dir.glob("*.yaml"))
    assert len(manifest_files) >= 4
    for manifest_path in manifest_files:
        result = runner.invoke(app, ["doctor", str(manifest_path)])
        assert result.exit_code == 0, f"Doctor failed on template {manifest_path}: {result.output}"
        assert "Manifest valid" in result.output


def test_plugin_templates_are_valid():
    plugin_files = [
        ROOT / "examples/templates/plugins/PLUGIN.md",
        ROOT / "examples/plugin/PLUGIN.md",
    ]
    for plugin_path in plugin_files:
        assert plugin_path.exists()
        entry = read_plugin_entry(plugin_path, "project")
        assert entry.name
        assert entry.description
        assert entry.contract_version == "1"


def test_documentation_guides_exist_and_accessible():
    expected_guides = [
        "quickstart.md",
        "cheatsheet.md",
        "agent-integration.md",
        "team-collaboration.md",
        "templates.md",
        "work-and-events.md",
        "context-and-handoff.md",
        "history-and-reports.md",
        "plugins.md",
        "profiles-and-sharing.md",
        "learning-topic.md",
    ]
    guides_dir = ROOT / "docs/guides"
    for guide in expected_guides:
        file_path = guides_dir / guide
        assert file_path.exists(), f"Guide {guide} should exist"
        content = file_path.read_text(encoding="utf-8")
        assert len(content.strip()) > 100, f"Guide {guide} should have meaningful content"
