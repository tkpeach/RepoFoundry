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
project_id: test-project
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
    assert run(app, ['work', 'close', wid] + opt).exit_code == 0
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
    assert len(s.store.events('test-project')) == 1
    lines = [e.model_dump_json()]
    assert s.import_events(lines) == 0
    other = e.model_copy(update={'project_id': 'other'})
    with pytest.raises(StoreError):
        s.import_events([other.model_dump_json()])


def test_export_import_and_invalid_verification(root, tmp_path):
    """验证 JSONL 可重建状态，并拒绝不支持的验证状态。"""
    s = WorkService(root)
    wid = uuid4()
    s.record(wid, 'WorkOpened', {'title': 'Recovery'})
    with pytest.raises(StoreError):
        s.record(wid, 'CheckpointRecorded', {'status': 'open', 'progress': 'x', 'verification_status': 'success', 'verification_scope': 'x', 'evidence': ['x'], 'unresolved': []})
    assert len(s.store.events('test-project')) == 1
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
    assert len(s.store.events('test-project')) == 1
    with pytest.raises(ValueError):
        s.import_events([event.model_dump_json(), '{invalid'])
    assert len(s.store.events('test-project')) == 1
