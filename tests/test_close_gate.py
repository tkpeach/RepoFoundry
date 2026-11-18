"""验证关闭门禁、验证条件变更和历史事件重放。"""
import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from typer.testing import CliRunner

from repofoundry.cli import app
from repofoundry.models import DevelopmentEvent
from repofoundry.store import StoreError
from repofoundry.work import WorkService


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


def run(root, *args):
    return CliRunner().invoke(app, [*args, '--project', str(root)])


def test_gate_criteria_change_and_replay(root):
    wid = run(root, 'work', 'open', 'Change').stdout.strip().split()[-1]
    s = WorkService(root)
    assert run(root, 'work', 'close', wid, '--reason', 'Done').exit_code != 0
    assert len(s.store.events()) == 1
    assert run(root, 'work', 'criteria', wid, '--text', 'Tests pass', '--reason', 'Initial').exit_code == 0
    assert run(root, 'work', 'checkpoint', wid, '--progress', 'done', '--verification', 'passed', '--scope', 'tests', '--evidence', 'log: passed').exit_code == 0
    assert run(root, 'work', 'criteria', wid, '--text', 'Manual review', '--reason', 'Environment unavailable').exit_code == 0
    blocked = run(root, 'work', 'close', wid, '--reason', 'Done')
    assert blocked.exit_code != 0 and 'must be recorded as passed' in blocked.output
    assert s.status()[wid].verification_status == 'unknown'
    assert run(root, 'work', 'checkpoint', wid, '--progress', 'reviewed', '--verification', 'passed', '--scope', 'manual', '--evidence', 'review record').exit_code == 0
    assert run(root, 'work', 'close', wid, '--reason', '  ').exit_code != 0
    assert run(root, 'work', 'close', wid, '--reason', 'Manual review complete').exit_code == 0
    assert WorkService(root).status()[wid].close_reason == 'Manual review complete'
    history = json.loads(run(root, 'work', 'handoff', wid, '--history').stdout)['history']['criteria_changes']
    assert [e['payload']['criteria'] for e in history] == ['Tests pass', 'Manual review']
    assert history[1]['payload']['previous_criteria_event_id'] == history[0]['event_id']


def test_direct_and_imported_close_cannot_bypass_gate(root):
    s = WorkService(root)
    wid = uuid4()
    s.record(wid, 'WorkOpened', {'title': 'Gate'})
    event = DevelopmentEvent(event_id=uuid4(), work_id=wid, schema_version='0.1', occurred_at=datetime.now(timezone.utc), source='test', event_type='WorkStatusChanged', assertion_kind='human-judgment', payload={'status': 'closed', 'reason': 'Done'})
    with pytest.raises(StoreError, match='verification criteria'):
        s.store.append([event])
    with pytest.raises(StoreError):
        s.import_events([event.model_dump_json()])
    assert s.status()[str(wid)].status == 'open'


def test_old_closed_events_remain_replayable(root):
    s = WorkService(root)
    wid = uuid4()
    opened = s.record(wid, 'WorkOpened', {'title': 'Old work'})
    close = DevelopmentEvent(event_id=uuid4(), work_id=wid, schema_version='0.1', occurred_at=datetime.now(timezone.utc), source='legacy', event_type='WorkStatusChanged', assertion_kind='human-judgment', payload={'status': 'closed'})
    with sqlite3.connect(s.store.path) as db:
        db.execute('INSERT INTO events(event_id, body) VALUES (?, ?)', (str(close.event_id), close.model_dump_json()))
    assert WorkService(root).status()[str(wid)].status == 'closed'
    assert opened.work_id == wid


def test_closed_work_export_import_and_duplicate(root, tmp_path):
    wid = run(root, 'work', 'open', 'Portable').stdout.strip().split()[-1]
    assert run(root, 'work', 'criteria', wid, '--text', 'Reviewed', '--reason', 'Initial').exit_code == 0
    assert run(root, 'work', 'checkpoint', wid, '--progress', 'done', '--verification', 'passed', '--scope', 'review', '--evidence', 'review log').exit_code == 0
    assert run(root, 'work', 'close', wid, '--reason', 'Reviewed').exit_code == 0
    exported = run(root, 'events', 'export')
    path = tmp_path / 'events.jsonl'
    path.write_text(exported.stdout)
    WorkService(root).store.path.unlink()
    imported = run(root, 'events', 'import', str(path))
    assert imported.exit_code == 0, imported.output
    assert WorkService(root).status()[wid].close_reason == 'Reviewed'
    assert run(root, 'events', 'import', str(path)).stdout.strip() == 'Events persisted: 0'


def test_import_order_and_explicit_dependencies_ignore_timestamps(root):
    from datetime import timedelta

    service = WorkService(root)
    wid = uuid4()
    opened = service.record(wid, 'WorkOpened', {'title': 'Ordering'})
    criteria = service.record(wid, 'VerificationCriteriaSet', {'criteria': 'Review', 'reason': 'Initial'})
    checkpoint = service.record(wid, 'CheckpointRecorded', {'status': 'open', 'progress': 'done', 'verification_status': 'passed', 'verification_scope': 'review', 'evidence': ['review log'], 'unresolved': []})
    # 时间刻意逆序：重放仍应遵守事件流顺序和显式引用。
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    opened = opened.model_copy(update={'occurred_at': base + timedelta(days=2)})
    criteria = criteria.model_copy(update={'occurred_at': base + timedelta(days=1)})
    checkpoint = checkpoint.model_copy(update={'occurred_at': base})
    service.store.path.unlink()
    def lines(events):
        return [e.model_dump_json(exclude_unset=True) for e in events]
    with pytest.raises(StoreError):
        service.import_events(lines([opened, checkpoint, criteria]))
    assert service.store.events() == []
    assert service.import_events(lines([opened, criteria, checkpoint])) == 3
    assert service.status()[str(wid)].verification_status == 'passed'
    assert checkpoint.payload['criteria_event_id'] == str(criteria.event_id)


def test_import_rejects_missing_or_stale_criteria_reference(root):
    service = WorkService(root)
    wid = uuid4()
    service.record(wid, 'WorkOpened', {'title': 'Dependency'})
    first = service.record(wid, 'VerificationCriteriaSet', {'criteria': 'Tests', 'reason': 'Initial'})
    second = service.record(wid, 'VerificationCriteriaSet', {'criteria': 'Review', 'reason': 'Changed'})
    checkpoint = DevelopmentEvent(event_id=uuid4(), work_id=wid, schema_version='0.1', occurred_at=datetime.now(timezone.utc), source='test', event_type='CheckpointRecorded', assertion_kind='human-judgment', payload={'status': 'open', 'progress': 'done', 'verification_status': 'passed', 'verification_scope': 'review', 'evidence': ['review'], 'unresolved': [], 'criteria_event_id': str(first.event_id)})
    with pytest.raises(StoreError, match='current verification criteria'):
        service.import_events([checkpoint.model_dump_json()])
    assert service.status()[str(wid)].verification_criteria_event_id == second.event_id
    assert len(service.store.events()) == 3
