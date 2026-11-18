"""通过隔离的接入项目验证 M1 生命周期、事务和事件交换。"""
import json
from uuid import uuid4

import pytest
from typer.testing import CliRunner

from repofoundry.cli import app
from repofoundry.store import StoreError
from repofoundry.work import WorkService


@pytest.fixture
def root(tmp_path):
    """为每个测试创建独立 Manifest 和 SQLite 路径。"""
    (tmp_path / '.foundation').mkdir()
    (tmp_path / '.foundation/project.yaml').write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")
    return tmp_path


def test_cli_lifecycle_and_replay(root):
    """从 CLI 开始工作，记录检查点，重建状态并关闭工作。"""
    run = CliRunner().invoke
    opt = ['--project', str(root)]
    opened = run(app, ['work', 'open', 'Fix issue'] + opt)
    assert opened.exit_code == 0, opened.output
    wid = opened.stdout.strip().split()[-1]
    checkpoint = run(app, ['work', 'checkpoint', wid, '--progress', 'done', '--verification', 'not-run', '--scope', 'manual', '--evidence', 'git:abc', '--unresolved', 'review'] + opt)
    assert checkpoint.exit_code == 0, checkpoint.output
    status = json.loads(run(app, ['work', 'status'] + opt).stdout)
    assert status[0]['work_id'] == wid and status[0]['unresolved'] == ['review']
    assert status[0]['verification_status'] == 'not-run'
    assert run(app, ['work', 'close', wid, '--reason', 'Completed'] + opt).exit_code != 0
    assert run(app, ['work', 'criteria', wid, '--text', 'Manual review', '--reason', 'Initial criteria'] + opt).exit_code == 0
    assert run(app, ['work', 'checkpoint', wid, '--progress', 'done', '--verification', 'passed', '--scope', 'manual', '--evidence', 'review: passed'] + opt).exit_code == 0
    assert run(app, ['work', 'close', wid, '--reason', 'Completed'] + opt).exit_code == 0
    assert json.loads(run(app, ['work', 'status'] + opt).stdout) == []
    assert json.loads(run(app, ['work', 'status', '--all'] + opt).stdout)[0]['status'] == 'closed'
    assert run(app, ['work', 'close', wid] + opt).exit_code != 0


def test_idempotent_import_and_atomic_rollback(root):
    """重复事件幂等，冲突或无效批次不会留下部分写入。"""
    s = WorkService(root)
    wid = uuid4()
    e = s.record(wid, 'WorkOpened', {'title': 'test'})
    assert s.store.append([e]) == 0
    changed = e.model_copy(update={'payload': {'title': 'other'}})
    with pytest.raises(StoreError, match='conflict'):
        s.store.append([changed])
    new = e.model_copy(update={'event_id': uuid4(), 'work_id': uuid4()})
    invalid = e.model_copy(update={'event_id': uuid4(), 'event_type': 'CheckpointRecorded', 'payload': {}})
    with pytest.raises(StoreError):
        s.store.append([new, invalid])
    assert len(s.store.events()) == 1
    lines = [e.model_dump_json()]
    assert s.import_events(lines) == 0


def test_export_import_and_invalid_verification(root, tmp_path):
    """验证 JSONL 可重建状态，并拒绝不支持的验证状态。"""
    s = WorkService(root)
    wid = uuid4()
    s.record(wid, 'WorkOpened', {'title': 'Recovery'})
    with pytest.raises(StoreError):
        s.record(wid, 'CheckpointRecorded', {'status': 'open', 'progress': 'x', 'verification_status': 'success', 'verification_scope': 'x', 'evidence': ['x'], 'unresolved': []})
    assert len(s.store.events()) == 1
    exported = CliRunner().invoke(app, ['events', 'export', '--project', str(root)])
    assert exported.exit_code == 0
    s.store.path.unlink()
    file = tmp_path / 'events.jsonl'
    file.write_text(exported.stdout)
    result = CliRunner().invoke(app, ['events', 'import', str(file), '--project', str(root)])
    assert result.exit_code == 0, result.output
    assert WorkService(root).status()[str(wid)].title == 'Recovery'
    assert CliRunner().invoke(app, ['events', 'import', str(file), '--project', str(root)]).stdout.strip() == 'Events persisted: 0'


def test_concurrent_retries_and_invalid_json_import(root):
    """并发重试不重复写入，损坏的导入不会改变已有事件。"""
    from concurrent.futures import ThreadPoolExecutor

    s = WorkService(root)
    event = s.record(uuid4(), 'WorkOpened', {'title': 'Concurrent retry'})
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: s.store.append([event]), range(8)))
    assert results == [0] * 8
    assert len(s.store.events()) == 1
    with pytest.raises(ValueError):
        s.import_events([event.model_dump_json(), '{invalid'])
    assert len(s.store.events()) == 1


def test_legacy_store_is_readable_and_mixed_legacy_ids_are_rejected(root):
    import sqlite3
    from datetime import datetime, timezone
    from repofoundry.models import DevelopmentEvent

    path = root / '.foundation/events.sqlite3'
    first = DevelopmentEvent(event_id=uuid4(), project_id='legacy-a', work_id=uuid4(),
                             schema_version='0.1', occurred_at=datetime.now(timezone.utc),
                             source='cli', event_type='WorkOpened', assertion_kind='human-judgment',
                             payload={'title': 'Legacy'})
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE, project_id TEXT NOT NULL, body TEXT NOT NULL)')
        db.execute('INSERT INTO events(event_id, project_id, body) VALUES (?, ?, ?)', (str(first.event_id), 'legacy-a', first.model_dump_json()))
    service = WorkService(root)
    assert service.status()[str(first.work_id)].title == 'Legacy'
    assert json.loads(CliRunner().invoke(app, ['events', 'export', '--project', str(root)]).stdout)['project_id'] == 'legacy-a'
    fresh = service.record(uuid4(), 'WorkOpened', {'title': 'New'})
    assert 'project_id' not in json.loads(CliRunner().invoke(app, ['events', 'export', '--project', str(root)]).stdout.splitlines()[1])
    assert service.store.append([fresh]) == 0
    second = first.model_copy(update={'event_id': uuid4(), 'work_id': uuid4(), 'project_id': 'legacy-b'})
    with pytest.raises(StoreError, match='multiple project IDs'):
        service.store.append([second])
    assert len(service.store.events()) == 2
