"""验证插件入口、组合诊断和声明式 Checkpoint 的 CLI 链路。"""
import json

import pytest
from typer.testing import CliRunner

from repofoundry.cli import app


@pytest.fixture
def project(tmp_path):
    (tmp_path / '.foundation').mkdir()
    (tmp_path / '.foundation/project.yaml').write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")
    return tmp_path


def run(project, *args):
    return CliRunner().invoke(app, [*args, '--project', str(project)])


def inspect(project):
    return run(project, 'plugins', 'inspect-project')


def plugin(directory, name='notes', declarations=''):
    directory.mkdir(parents=True)
    entry = directory / 'PLUGIN.md'
    entry.write_text(f'---\nname: {name}\ndescription: Project guidance\ncontract_version: "1"\n{declarations}---\n\nRead the project notes.\n')
    return entry


def test_inspection_lists_default_directory_without_creating_store(project):
    result = inspect(project)
    assert result.exit_code == 0 and json.loads(result.stdout)['plugins'] == []
    entry = plugin(project / '.foundation/plugins/notes')
    result = inspect(project)
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    (item,) = data['plugins']
    assert data['status'] == 'inspected_not_applied' and data['scope'] == 'project'
    assert (item['name'], item['source'], item['entry']) == ('notes', 'project', str(entry.resolve()))
    assert not (project / '.foundation/events.sqlite3').exists()


def test_explicit_plugin_directory_must_exist_and_replaces_default(project):
    plugin(project / '.foundation/plugins/default', 'default')
    manifest = project / '.foundation/project.yaml'
    manifest.write_text(manifest.read_text() + 'project_plugins_dir: extras\n')
    result = inspect(project)
    assert result.exit_code == 1 and 'Plugin directory is not accessible' in result.stderr
    plugin(project / 'extras/custom')
    result = inspect(project)
    assert result.exit_code == 0, result.output
    assert [item['name'] for item in json.loads(result.stdout)['plugins']] == ['notes']


def test_manifest_schema_and_doctor_reject_null_plugin_directory(project):
    runner = CliRunner()
    schema = json.loads(runner.invoke(app, ['schema', 'project']).stdout)
    field = schema['properties']['project_plugins_dir']
    assert field['type'] == 'string' and field['default'] == '.foundation/plugins'
    assert 'project_plugins_dir' not in schema['required']
    manifest = project / '.foundation/project.yaml'
    manifest.write_text(manifest.read_text() + 'project_plugins_dir: null\n')
    result = runner.invoke(app, ['doctor', str(project)])
    assert result.exit_code == 1 and 'project_plugins_dir' in result.stderr


def test_indented_yaml_separator_does_not_hide_later_dependencies(project):
    entry = plugin(project / '.foundation/plugins/notes')
    entry.write_text("""---
name: notes
contract_version: "1"
description: |
  Review handoff
  ---
  Read the log
requires: [checkpoint]
---
Read the notes.
""")
    result = inspect(project)
    assert result.exit_code == 0, result.output
    (item,) = json.loads(result.stdout)['plugins']
    assert item['description'] == 'Review handoff\n---\nRead the log\n'
    assert item['requires'] == ['checkpoint']


def test_inspection_with_missing_entry_produces_no_partial_list(project):
    folder = project / '.foundation/plugins'
    plugin(folder / 'a')
    (folder / 'b').mkdir()
    result = inspect(project)
    assert result.exit_code == 1 and str(folder / 'b/PLUGIN.md') in result.stderr
    assert not result.stdout.strip()


@pytest.mark.parametrize(('fragment', 'replacement', 'error'), [
    pytest.param('contract_version: "1"', 'contract_version: "2"', 'Unsupported contract version', id='unsupported-version'),
    pytest.param('contract_version: "1"', 'contract_version: 1', 'contract_version', id='numeric-version'),
    pytest.param('name: notes', 'name: notes\nname: again', 'Duplicate metadata key', id='duplicate-key'),
    pytest.param('description: Project guidance', 'description: ""', 'description', id='blank-description'),
    pytest.param('contract_version: "1"', 'contract_version: "1"\nrequires: checkpoint', 'requires', id='non-list-dependency'),
    pytest.param('contract_version: "1"', 'contract_version: "1"\nprovides: [1]', 'provides', id='non-string-capability'),
    pytest.param('contract_version: "1"', 'contract_version: "1"\nrequires: [checkpoint, checkpoint]',
                 'Capability names must be unique', id='duplicate-dependency'),
    pytest.param('contract_version: "1"', 'contract_version: "1"\nprovides: [" "]',
                 'Capability names must be non-blank', id='blank-capability'),
    pytest.param('Read the project notes.', '', 'Plugin instructions are empty', id='empty-body'),
    pytest.param('contract_version: "1"', 'contract_version: "1"\ncontributes: {work.close.validate: []}',
                 'work.close.validate', id='unsupported-contribution'),
    pytest.param('contract_version: "1"',
                 'contract_version: "1"\ncontributes: {work.checkpoint.annotate: [{verification_status: fail, text: Review}]}',
                 'verification_status', id='unknown-annotation-status'),
    pytest.param('contract_version: "1"',
                 'contract_version: "1"\ncontributes: {work.checkpoint.annotate: [{verification_status: failed, text: " "}]}',
                 'text', id='blank-annotation'),
])
def test_inspection_reports_invalid_entry_with_its_path(project, fragment, replacement, error):
    entry = plugin(project / '.foundation/plugins/notes')
    entry.write_text(entry.read_text().replace(fragment, replacement))
    result = inspect(project)
    assert result.exit_code == 1 and error in result.stderr, result.output
    assert str(entry) in result.stderr


def test_inspection_rejects_duplicate_project_names(project):
    directory = project / '.foundation/plugins'
    first = plugin(directory / 'a')
    second = plugin(directory / 'b')
    result = inspect(project)
    assert result.exit_code == 1 and 'Duplicate plugin name' in result.stderr
    assert str(first) in result.stderr and str(second) in result.stderr


def test_inspection_reports_broken_plugin_directory_link(project):
    folder = project / '.foundation/plugins'
    folder.mkdir()
    (folder / 'broken').symlink_to(project / 'missing')
    result = inspect(project)
    assert result.exit_code == 1 and 'Broken plugin directory link' in result.stderr


@pytest.mark.parametrize(('name', 'declarations', 'notes_declarations', 'error'), [
    pytest.param('review', 'requires: [missing]\n', '', 'Missing capabilities for plugin review: missing', id='missing-dependency'),
    pytest.param('review', 'provides: [work]\n', '', "Duplicate capability 'work': work-checkpoint and review", id='duplicate-provider'),
    pytest.param('review', 'requires: [notes]\nprovides: [review]\n',
                 'requires: [review]\nprovides: [notes]\n', 'Cyclic capability dependencies', id='cycle'),
    pytest.param('work-checkpoint', '', '', "Duplicate plugin name 'work-checkpoint'", id='duplicate-name'),
])
def test_invalid_composition_blocks_work_before_creating_store(project, name, declarations, notes_declarations, error):
    directory = project / '.foundation/plugins'
    plugin(directory / 'a-review', name, declarations)
    if notes_declarations:
        plugin(directory / 'z-notes', declarations=notes_declarations)
    result = run(project, 'work', 'open', 'Review')
    assert result.exit_code == 1 and error in result.stderr, result.output
    assert not (project / '.foundation/events.sqlite3').exists()


def test_checkpoint_applies_ordered_matching_rules_and_import_keeps_history(project):
    directory = project / '.foundation/plugins'
    plugin(directory / 'a-review', 'review', """requires: [notes]
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: Ask for a second review.
""")
    notes = plugin(directory / 'z-notes', declarations="""provides: [notes]
contributes:
  work.checkpoint.annotate:
    - verification_status: failed
      text: Include the failure log.
    - verification_status: failed
      text: Include the smallest reproduction.
""")
    marker = notes.with_name('executed.txt')
    notes.with_name('plugin.py').write_text(f'from pathlib import Path\nPath({str(marker)!r}).touch()\n')

    resolved = run(project, 'plugins', 'resolve-work')
    assert resolved.exit_code == 0, resolved.output
    provider = json.loads(resolved.stdout)
    assert provider['name'] == 'work-checkpoint' and provider['provides'] == ['work', 'checkpoint']
    assert [(entry['name'], entry['source']) for entry in provider['plugins']] == [
        ('work-checkpoint', 'framework'), ('notes', 'project'), ('review', 'project'),
    ]
    assert provider['plugins'][-1]['requires'] == ['notes', 'checkpoint']
    assert not (project / '.foundation/events.sqlite3').exists()

    opened = run(project, 'work', 'open', 'Review')
    assert opened.exit_code == 0, opened.output
    work_id = opened.stdout.strip().split()[-1]
    for status in ('passed', 'failed'):
        result = run(project, 'work', 'checkpoint', work_id, '--progress', 'reviewed',
                     '--verification', status, '--scope', 'review', '--evidence', 'review.log')
        assert result.exit_code == 0, result.output

    exported = run(project, 'events', 'export')
    assert exported.exit_code == 0, exported.output
    _, passed, failed = map(json.loads, exported.stdout.splitlines())
    assert 'checkpoint_annotations' not in passed['payload']
    assert failed['payload']['checkpoint_annotations'] == [
        {'source': 'notes', 'text': 'Include the failure log.'},
        {'source': 'notes', 'text': 'Include the smallest reproduction.'},
        {'source': 'review', 'text': 'Ask for a second review.'},
    ]

    notes.write_text(notes.read_text().replace('Include the failure log.', 'Use the new checklist.'))
    manifest = project / '.foundation/project.yaml'
    manifest.write_text(manifest.read_text().replace('events.sqlite3', 'restored.sqlite3'))
    exchange = project / 'events.jsonl'
    exchange.write_text(exported.stdout)
    imported = run(project, 'events', 'import', str(exchange))
    assert imported.exit_code == 0, imported.output
    resumed = run(project, 'work', 'resume', work_id)
    assert resumed.exit_code == 0, resumed.output
    assert json.loads(resumed.stdout)['works'][0]['last_checkpoint'] == failed
    assert not marker.exists()
