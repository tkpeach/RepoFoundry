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


def test_interactive_report_features(tmp_path):
    from uuid import uuid4
    from html.parser import HTMLParser
    from repofoundry.work import WorkService

    class Checker(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids = set()
            self.anchors = []
            self.external_assets = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if "id" in attrs:
                self.ids.add(attrs["id"])
            if tag == "a" and attrs.get("href", "").startswith("#"):
                self.anchors.append(attrs["href"][1:])
            if tag in ("link", "script", "img"):
                self.external_assets.append(tag)

    folder = tmp_path / ".foundation"
    folder.mkdir()
    (folder / "project.yaml").write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")

    service = WorkService(tmp_path)
    work = uuid4()
    service.record(work, "WorkOpened", {"title": "Feature refactoring"})
    service.record(work, "VerificationCriteriaSet", {"criteria": "Run all tests", "reason": "Gate"})
    service.record(work, "CheckpointRecorded", {
        "status": "open", "progress": "Wrote unit tests", "verification_status": "failed",
        "verification_scope": "unit tests", "evidence": ["test_out.log"], "unresolved": ["Fix bug #1"],
    })
    service.record(work, "EvidenceAttached", {"evidence": "Architectural decision"})

    for kind in ("timeline", "review"):
        out = tmp_path / f"{kind}.html"
        res = runner.invoke(app, ["report", kind, "--output", str(out), "--project", str(tmp_path)])
        assert res.exit_code == 0, res.output
        html = out.read_text(encoding="utf-8")
        chk = Checker()
        chk.feed(html)
        assert not chk.external_assets
        assert set(chk.anchors) <= chk.ids
        assert "filter-toolbar" in html
        assert "filter-all" in chk.ids
        assert "toggle-compact" in chk.ids
        assert "json-details" in html
        assert "stats-grid" in html
        assert "back-to-top" in html
        assert "top" in chk.ids
        if kind == "timeline":
            assert "timeline-track" in html

    handoff_out = tmp_path / "handoff.html"
    res = runner.invoke(app, ["report", "handoff", "--work", str(work), "--output", str(handoff_out), "--project", str(tmp_path)])
    assert res.exit_code == 0, res.output
    h_html = handoff_out.read_text(encoding="utf-8")
    h_chk = Checker()
    h_chk.feed(h_html)
    assert not h_chk.external_assets
    assert set(h_chk.anchors) <= h_chk.ids
    assert "repofoundry work resume" in h_html
    assert "action-hero" in h_html
    assert "nav-chip" in h_html
    assert "stats-grid" in h_html
    assert "checklist" in h_html
    assert "back-to-top" in h_html
    assert "top" in h_chk.ids

