"""验证 Work 扩展的隔离、事务和观察行为。"""
from uuid import uuid4

import pytest
from typer.testing import CliRunner

from repofoundry import framework
from repofoundry.cli import app
from repofoundry.work import WorkService
from repofoundry.work_extensions import WorkContribution, WorkExtensions


@pytest.fixture
def root(tmp_path):
    (tmp_path / '.foundation').mkdir()
    (tmp_path / '.foundation/project.yaml').write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")
    return tmp_path


@pytest.fixture
def checkpoint():
    return {
        'status': 'open', 'progress': 'done', 'verification_status': 'passed',
        'verification_scope': 'review', 'evidence': ['base'], 'unresolved': [],
    }


def test_checkpoint_suggestions_are_explicit_and_read_only(root, checkpoint):
    def suggest(work, payload):
        payload['progress'] = 'changed'
        return ['Review notes']

    service = WorkService(root, WorkExtensions([WorkContribution('learning', suggest_checkpoint=suggest)]))
    work_id = uuid4()
    opened = service.record(work_id, 'WorkOpened', {'title': 'Review'})
    assert service.checkpoint_suggestions(work_id, checkpoint) == [{'source': 'learning', 'text': 'Review notes'}]
    assert checkpoint['progress'] == 'done'
    assert service.store.events() == [opened]


def test_failing_suggestion_does_not_block_a_checkpoint(root, checkpoint):
    def suggest(work, payload):
        raise ValueError('unavailable')

    service = WorkService(root, WorkExtensions([WorkContribution('learning', suggest_checkpoint=suggest)]))
    work_id = uuid4()
    service.record(work_id, 'WorkOpened', {'title': 'Review'})
    with pytest.raises(ValueError, match='learning: suggestions failed'):
        service.checkpoint_suggestions(work_id, checkpoint)
    assert service.record(work_id, 'CheckpointRecorded', checkpoint).payload['progress'] == 'done'


def test_close_hook_runs_after_core_gate_and_rolls_back_import(root, checkpoint):
    checked = []

    def validate(work, event):
        checked.append(event.event_id)
        raise ValueError('needs project record')

    service = WorkService(root, WorkExtensions([WorkContribution('delivery', validate_close=validate)]))
    work_id = uuid4()
    opened = service.record(work_id, 'WorkOpened', {'title': 'Review'})
    with pytest.raises(ValueError, match='verification criteria'):
        service.record(work_id, 'WorkStatusChanged', {'status': 'closed', 'reason': 'done'})
    assert checked == []

    criteria = service.record(work_id, 'VerificationCriteriaSet', {'criteria': 'Review', 'reason': 'Initial'})
    recorded = service.record(work_id, 'CheckpointRecorded', checkpoint)
    close_payload = {'status': 'closed', 'reason': 'done'}
    with pytest.raises(ValueError, match='needs project record'):
        service.record(work_id, 'WorkStatusChanged', close_payload)
    evidence = opened.model_copy(update={'event_id': uuid4(), 'event_type': 'EvidenceAttached',
                                         'payload': {'evidence': 'transient'}})
    close = opened.model_copy(update={'event_id': uuid4(), 'event_type': 'WorkStatusChanged', 'payload': close_payload})
    with pytest.raises(ValueError, match='needs project record'):
        service.import_events([event.model_dump_json() for event in (evidence, close)])
    assert len(checked) == 2 and checked[-1] == close.event_id
    assert service.store.events() == [opened, criteria, recorded]


def test_observers_skip_replay_idempotent_retries_and_unsupported_events(root, checkpoint):
    seen = []
    service = WorkService(root, WorkExtensions([WorkContribution('observer', observe_committed=seen.append)]))
    work_id = uuid4()
    opened = service.record(work_id, 'WorkOpened', {'title': 'Review'})
    criteria = service.record(work_id, 'VerificationCriteriaSet', {'criteria': 'Review', 'reason': 'Initial'})
    recorded = service.record(work_id, 'CheckpointRecorded', checkpoint)
    service.record(work_id, 'EvidenceAttached', {'evidence': 'Review log'})
    closed = service.record(work_id, 'WorkStatusChanged', {'status': 'closed', 'reason': 'done'})
    service.status()
    assert service.import_events([recorded.model_dump_json()]) == 0
    assert seen == [opened, criteria, recorded, closed]


def test_context_contribution_cannot_replace_core_context(root):
    def context(result):
        result['works'].clear()
        return {'note': 'guidance'}

    service = WorkService(root, WorkExtensions([WorkContribution('project', context=context)]))
    work_id = uuid4()
    service.record(work_id, 'WorkOpened', {'title': 'Review'})
    result = service.context()
    assert result['works'][0]['work']['work_id'] == str(work_id)
    assert result['plugin_context'] == {'project': {'note': 'guidance'}}


def test_work_cli_requires_framework_entry_before_creating_store(root, monkeypatch):
    monkeypatch.setattr(framework, 'FRAMEWORK_PLUGINS', root / 'missing')
    result = CliRunner().invoke(app, ['work', 'open', 'Review', '--project', str(root)])
    assert result.exit_code == 1 and 'PLUGIN.md' in result.stderr
    assert not (root / '.foundation/events.sqlite3').exists()


def test_checkpoint_annotation_can_only_append_sourced_remarks(root, checkpoint):
    def annotate(work, payload):
        payload['verification_status'] = 'failed'
        payload['evidence'].clear()
        return ['Include the review log.']

    service = WorkService(root, WorkExtensions([WorkContribution('delivery', annotate_checkpoint=annotate)]))
    work_id = uuid4()
    service.record(work_id, 'WorkOpened', {'title': 'Review'})
    event = service.record(work_id, 'CheckpointRecorded', checkpoint)
    assert event.payload == {
        **checkpoint,
        'checkpoint_annotations': [{'source': 'delivery', 'text': 'Include the review log.'}],
    }
    assert checkpoint['verification_status'] == 'passed' and checkpoint['evidence'] == ['base']
    with pytest.raises(ValueError, match='At least one evidence reference'):
        service.record(work_id, 'CheckpointRecorded', {**checkpoint, 'evidence': []})
    assert service.store.events()[-1] == event


@pytest.mark.parametrize('raises', [False, True], ids=['blank-remark', 'callback-exception'])
def test_annotation_failure_leaves_checkpoint_unwritten(root, checkpoint, raises):
    def annotate(work, payload):
        if raises:
            raise RuntimeError('failed to prepare note')
        return ['']

    service = WorkService(root, WorkExtensions([WorkContribution('delivery', annotate_checkpoint=annotate)]))
    work_id = uuid4()
    opened = service.record(work_id, 'WorkOpened', {'title': 'Review'})
    with pytest.raises(ValueError, match='delivery: annotations'):
        service.record(work_id, 'CheckpointRecorded', checkpoint)
    assert service.store.events() == [opened]


def test_cli_reports_observer_failure_and_continues_after_commit(root, monkeypatch):
    seen = []

    def first(event):
        seen.append(('first', WorkService(root).store.events()[-1]))
        event.payload.clear()
        raise ValueError('notification failed')

    def second(event):
        seen.append(('second', event))

    def create_service(path, extensions, *, manifest):
        return WorkService(path, WorkExtensions([
            *extensions.contributions,
            WorkContribution('first', observe_committed=first),
            WorkContribution('second', observe_committed=second),
        ]), manifest=manifest)

    monkeypatch.setattr(framework, 'WORK_PROVIDER', framework.WorkProviderBinding('work-checkpoint', create_service))
    result = CliRunner().invoke(app, ['work', 'open', 'Review', '--project', str(root)])
    assert result.exit_code == 0 and 'Work opened and persisted:' in result.stdout
    assert 'Observer failed after persistence: first' in result.stderr
    assert 'notification failed' in result.stderr
    (stored,) = WorkService(root).store.events()
    assert stored.payload == {'title': 'Review'}
    assert seen == [('first', stored), ('second', stored)]
