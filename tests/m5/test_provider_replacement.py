"""验证替换框架提供者并切回后，原 Work 和项目扩展仍可使用。"""
import json

from typer.testing import CliRunner

from repofoundry import framework
from repofoundry.cli import app
from repofoundry.work import WorkService


def test_replacement_and_rollback_preserve_work_and_project_contributions(tmp_path, monkeypatch):
    root = tmp_path
    (root / ".foundation").mkdir()
    (root / ".foundation/project.yaml").write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")

    runner = CliRunner()
    options = ['--project', str(root)]
    opened = runner.invoke(app, ['work', 'open', 'Carry forward', *options])
    assert opened.exit_code == 0, opened.output
    work_id = opened.stdout.strip().split()[-1]
    entry = root / '.foundation/plugins/review/PLUGIN.md'
    entry.parent.mkdir(parents=True)
    entry.write_text("""---
name: review
description: Record failed verification.
contract_version: "1"
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: Review the log.
---
Review the log.
""")
    replacement = root / 'framework/work-replacement/PLUGIN.md'
    replacement.parent.mkdir(parents=True)
    replacement.write_text("""---
name: work-replacement
description: Alternate Work implementation for compatibility testing.
contract_version: "1"
provides: [work, checkpoint]
---
Use the same Work commands.
""")

    class ReplacementWorkService(WorkService):
        def context(self, *args, **kwargs):
            return dict(super().context(*args, **kwargs), test_provider='work-replacement')

    monkeypatch.setattr(framework, 'FRAMEWORK_PLUGINS', replacement.parent.parent)
    monkeypatch.setattr(framework, 'WORK_PROVIDER',
                        framework.WorkProviderBinding('work-replacement', ReplacementWorkService))
    result = runner.invoke(app, ['work', 'checkpoint', work_id, '--progress', 'Investigating',
                                '--verification', 'failed', '--scope', 'tests', '--evidence', 'failure.log', *options])
    assert result.exit_code == 0, result.output
    result = runner.invoke(app, ['work', 'resume', work_id, *options])
    assert result.exit_code == 0, result.output
    context = json.loads(result.stdout)
    assert context.pop('test_provider') == 'work-replacement'
    (work,) = context['works']
    assert work['work']['title'] == 'Carry forward'
    assert work['last_checkpoint']['payload']['checkpoint_annotations'] == [
        {'source': 'review', 'text': 'Review the log.'},
    ]
    monkeypatch.undo()
    restored = runner.invoke(app, ['work', 'resume', work_id, *options])
    assert restored.exit_code == 0, restored.output
    assert json.loads(restored.stdout) == context
