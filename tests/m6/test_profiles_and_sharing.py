"""验证 Profile 匹配、插件候选回流和经验交换的 CLI 链路。"""
import json
import shutil
from uuid import uuid4

import pytest
from typer.testing import CliRunner

from repofoundry import framework
from repofoundry.cli import app
from repofoundry.models import ProjectProfile
from repofoundry.work import WorkService


def project(root, profiles=""):
    (root / ".foundation").mkdir(parents=True)
    (root / ".foundation/project.yaml").write_text("""protocol_version: "0.1"
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: Review}
recording_policy: advisory
""" + profiles, encoding="utf-8")
    return root


def run(root, *args):
    return CliRunner().invoke(app, [*args, "--project", str(root)])


def plugin_summaries(root):
    result = run(root, "plugins", "resolve-work")
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


@pytest.mark.parametrize("profiles", [(), ("learning",), ("delivery", "experimental"), ("learning", "delivery", "experimental")],
                         ids=["unconfigured", "learning", "delivery-and-experimental", "all"])
def test_profile_resolution_preserves_the_default_work_provider(tmp_path, profiles):
    config = "profiles: " + json.dumps(profiles) + "\n" if profiles else ""
    root = project(tmp_path / "project", config)
    resolved = plugin_summaries(root)
    assert resolved["name"] == "work-checkpoint"
    assert resolved.get("profiles", []) == list(profiles)
    profile_plugins = [item for item in resolved["plugins"] if item["name"].startswith("profile-")]
    assert [resolved["plugins"][0]["name"], *[item["name"] for item in profile_plugins]] == [
        "work-checkpoint", *[f"profile-{profile}" for profile in profiles],
    ]
    if "learning" not in profiles and "delivery" not in profiles:
        assert resolved["plugins"] == [resolved["plugins"][0], *profile_plugins]
    for item, profile in zip(profile_plugins, profiles):
        assert item["matched_profiles"] == [profile]
        assert item["provides"] == [f"{profile}-guidance"]
    assert not (root / ".foundation/events.sqlite3").exists()


@pytest.mark.parametrize("profiles", ["[unrecognized]", "[learning, learning]"],
                         ids=["unknown-profile", "duplicate-profile"])
def test_invalid_profiles_fail_before_work_is_created(tmp_path, profiles):
    root = project(tmp_path / "project", f"profiles: {profiles}\n")
    result = run(root, "work", "open", "Blocked")
    assert result.exit_code == 1 and "profiles" in result.stderr
    assert not (root / ".foundation/events.sqlite3").exists()


def test_missing_selected_profile_provider_reports_error_before_writing(tmp_path, monkeypatch):
    root = project(tmp_path / "project", "profiles: [learning]\n")
    packaged = tmp_path / "framework"
    shutil.copytree(framework.FRAMEWORK_PLUGINS / "work-checkpoint", packaged / "work-checkpoint")
    monkeypatch.setattr(framework, "FRAMEWORK_PLUGINS", packaged)
    result = run(root, "work", "open", "Blocked")
    assert result.exit_code == 1 and "profile-learning/PLUGIN.md" in result.stderr
    assert not (root / ".foundation/events.sqlite3").exists()


def test_project_candidate_can_be_reviewed_and_returned_to_framework_profiles(tmp_path, monkeypatch):
    source = project(tmp_path / "source", "profiles: [learning]\n")
    target = project(tmp_path / "target", "profiles: [learning]\n")
    local_plugin = source / ".foundation/plugins/review-practice"
    local_plugin.mkdir(parents=True)
    text = b"""---
name: review-practice
description: Share a review workflow.
contract_version: "1"
requires: [learning-guidance]
provides: [review-practice]
---

Preserve the source and limits of a review observation.
"""
    (local_plugin / "PLUGIN.md").write_bytes(text)
    (local_plugin / "helper.py").write_text("raise RuntimeError('must not run')", encoding="utf-8")
    review = tmp_path / "review"
    review.mkdir()
    candidate = review / "PLUGIN.md"
    result = run(source, "plugins", "prepare", "review-practice", "--output", str(candidate))
    assert result.exit_code == 0, result.output
    assert candidate.read_bytes() == text and list(review.iterdir()) == [candidate]
    assert not (source / ".foundation/events.sqlite3").exists()
    duplicate = run(source, "plugins", "prepare", "review-practice", "--output", str(candidate))
    assert duplicate.exit_code == 1 and candidate.read_bytes() == text

    # 维护者审核后随框架版本加入候选，项目无需复制框架插件。
    packaged = tmp_path / "framework"
    shutil.copytree(framework.FRAMEWORK_PLUGINS, packaged)
    adopted = packaged / "review-practice"
    adopted.mkdir()
    shutil.copyfile(candidate, adopted / "PLUGIN.md")
    monkeypatch.setattr(framework, "FRAMEWORK_PLUGINS", packaged)
    monkeypatch.setitem(framework.PROFILE_PLUGINS, "review-practice", (ProjectProfile.learning, ProjectProfile.delivery))
    resolved = plugin_summaries(target)
    (shared,) = [item for item in resolved["plugins"] if item["name"] == "review-practice"]
    assert shared["source"] == "framework" and shared["matched_profiles"] == ["learning"]

    duplicate = run(source, "plugins", "resolve-work")
    assert duplicate.exit_code == 1 and "Duplicate plugin name" in duplicate.stderr
    shutil.rmtree(local_plugin)
    assert any(item["name"] == "review-practice" for item in plugin_summaries(source)["plugins"])


def export_args(output, events):
    return [
        "experience", "export", "--source", "Source notes", "--title", "Fixture handoff",
        "--summary", "<script>private fixture</script>", "--kind", "agent-inference",
        "--unresolved", "Retest on a different platform", "--output", str(output),
        *[arg for event_id in events for arg in ("--event", str(event_id))],
    ]


def test_shared_experience_is_portable_and_keeps_payloads_in_source(tmp_path):
    source = project(tmp_path / "source")
    target = project(tmp_path / "target")
    service = WorkService(source)
    work_id = uuid4()
    opened = service.record(work_id, "WorkOpened", {"title": "Internal-only title"})
    chosen = service.record(work_id, "EvidenceAttached", {"evidence": "/private/test.log"}, assertion_kind="fact")
    untouched = service.record(work_id, "EvidenceAttached", {"evidence": "Unselected evidence"})
    original_store = service.store.path.read_bytes()
    share = tmp_path / "experience.json"
    result = run(source, *export_args(share, [chosen.event_id, opened.event_id]))
    assert result.exit_code == 0, result.output
    raw = share.read_text(encoding="utf-8")
    record = json.loads(raw)
    assert record["summary_kind"] == "agent-inference"
    assert record["source_project"] == "Source notes"
    assert [entry["event_id"] for entry in record["references"]] == [str(opened.event_id), str(chosen.event_id)]
    assert record["references"][-1]["assertion_kind"] == "fact"
    for private in ("Internal-only title", "/private/test.log", "Unselected evidence", str(untouched.event_id)):
        assert private not in raw
    assert service.store.path.read_bytes() == original_store

    transferred = shutil.copyfile(share, target / "shared.json")
    html = target / "shared.html"
    result = CliRunner().invoke(app, ["report", "experience", str(transferred), "--output", str(html)])
    assert result.exit_code == 0, result.output
    rendered = html.read_text(encoding="utf-8")
    assert "<script>" not in rendered and "&lt;script&gt;" in rendered
    assert "Retest on a different platform" in rendered and str(chosen.event_id) in rendered
    assert "@media print" in rendered and "prefers-color-scheme:dark" in rendered
    assert not (target / ".foundation/events.sqlite3").exists()
    retry = CliRunner().invoke(app, ["report", "experience", str(transferred), "--output", str(html)])
    assert retry.exit_code == 1 and html.read_text(encoding="utf-8") == rendered


def test_experience_export_rejects_unknown_events_and_preserves_existing_output(tmp_path):
    root = project(tmp_path / "project")
    service = WorkService(root)
    event = service.record(uuid4(), "WorkOpened", {"title": "Run"})
    output = tmp_path / "experience.json"
    failure = run(root, *export_args(output, [uuid4()]))
    assert failure.exit_code == 1 and "Events not found" in failure.stderr
    assert not output.exists()
    output.write_text("Keep this file", encoding="utf-8")
    failure = run(root, *export_args(output, [event.event_id]))
    assert failure.exit_code == 1 and output.read_text(encoding="utf-8") == "Keep this file"


def test_experience_renderer_rejects_unknown_exchange_version(tmp_path):
    data = tmp_path / "future.json"
    data.write_text('{"format_version":"2"}', encoding="utf-8")
    output = tmp_path / "future.html"
    result = CliRunner().invoke(app, ["report", "experience", str(data), "--output", str(output)])
    assert result.exit_code == 1 and "format_version" in result.stderr
    assert not output.exists()
