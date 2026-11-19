"""验证 M0 的 CLI、Schema 和配置诊断入口。"""
import json
from pathlib import Path

from typer.testing import CliRunner

from repofoundry.cli import app

runner = CliRunner()
ROOT = Path(__file__).resolve().parents[1]


def test_help_and_schemas():
    assert runner.invoke(app, ["--help"]).exit_code == 0
    for name in ("project", "work", "event"):
        result = runner.invoke(app, ["schema", name])
        assert result.exit_code == 0
        assert json.loads(result.stdout)["type"] == "object"
    assert runner.invoke(app, ["schema", "missing"]).exit_code != 0


def test_doctor_accepts_example_manifests():
    for name in ("cpp", "python"):
        result = runner.invoke(app, ["doctor", str(ROOT / "examples" / name)])
        assert result.exit_code == 0, result.output
        assert "Diagnostic only" in result.output


def test_doctor_failures(tmp_path):
    """缺失、损坏或不符合接入契约的配置应返回失败。"""
    assert runner.invoke(app, ["doctor", str(tmp_path)]).exit_code != 0
    folder = tmp_path / ".foundation"
    folder.mkdir()
    manifest = folder / "project.yaml"
    manifest.write_text("protocol_version: [broken", encoding="utf-8")
    assert runner.invoke(app, ["doctor", str(tmp_path)]).exit_code != 0
    valid = (ROOT / "examples/python/.foundation/project.yaml").read_text()
    manifest.write_text(valid.replace("protocol_version: '0.1'", "protocol_version: '9'"), encoding="utf-8")
    version = runner.invoke(app, ["doctor", str(tmp_path)])
    assert version.exit_code == 1 and "protocol_version" in version.stderr
    manifest.write_text(valid.replace("[work, checkpoint]", "[work]"), encoding="utf-8")
    missing = runner.invoke(app, ["doctor", str(tmp_path)])
    assert missing.exit_code == 1 and "Missing required capabilities: checkpoint" in missing.stderr


def test_automated_verification_can_use_external_entry(tmp_path):
    """自动验证可以依赖 CI，但必须提供非空白说明。"""
    folder = tmp_path / ".foundation"
    folder.mkdir()
    manifest = folder / "project.yaml"
    manifest.write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: automated, description: 'Run the CI pipeline'}
recording_policy: advisory
""", encoding="utf-8")
    assert runner.invoke(app, ["doctor", str(tmp_path)]).exit_code == 0
    manifest.write_text(manifest.read_text(encoding="utf-8").replace('Run the CI pipeline', '   '), encoding="utf-8")
    assert runner.invoke(app, ["doctor", str(tmp_path)]).exit_code != 0
