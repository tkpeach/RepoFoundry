"""验证跨会话上下文、Git 采集失败和不覆盖项目的 Codex 入口。"""
import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from repofoundry.cli import app
from repofoundry.work import WorkService


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / '.foundation'
    folder.mkdir()
    (folder / 'project.yaml').write_text("""protocol_version: '0.1'
event_store: .foundation/events.sqlite3
capabilities: [work, checkpoint]
verification: {kind: manual, description: manual}
recording_policy: advisory
""")
    return tmp_path


def invoke(*args):
    return CliRunner().invoke(app, list(args))


def test_cross_session_context_and_handoff(root):
    option = ('--project', str(root))
    opened = invoke('work', 'open', 'Fix issue', *option)
    wid = opened.stdout.strip().split()[-1]
    assert invoke('work', 'criteria', wid, '--text', 'Unit tests pass', '--reason', 'Initial criteria', *option).exit_code == 0
    failed = invoke('work', 'checkpoint', wid, '--progress', 'investigating', '--verification', 'failed', '--scope', 'unit tests', '--evidence', 'test log: failure', *option)
    assert failed.exit_code == 0, failed.output
    assert invoke('work', 'evidence', wid, '--text', 'Decision: use SQLite', '--kind', 'human-judgment', *option).exit_code == 0
    completed = invoke('work', 'checkpoint', wid, '--progress', 'fixed', '--verification', 'passed', '--scope', 'unit tests', '--evidence', 'test log: pass', '--unresolved', 'review', *option)
    assert completed.exit_code == 0
    # 每次 invoke 创建新服务，模拟跨调用读取持久化事件。
    resumed = json.loads(invoke('work', 'resume', wid, *option).stdout)
    entry = resumed['works'][0]
    assert entry['work']['progress'] == 'fixed'
    assert entry['last_checkpoint']['payload']['verification_status'] == 'passed'
    assert 'history' not in resumed and resumed['history_available'] == {'failed_checkpoints': 1, 'attached_evidence': 1, 'criteria_changes': 1}
    assert entry['work']['evidence'] == ['test log: pass']
    history = json.loads(invoke('work', 'resume', wid, '--history', *option).stdout)['history']
    assert history['failed_checkpoints'][0]['payload']['evidence'] == ['test log: failure']
    assert history['attached_evidence'][0]['assertion_kind'] == 'human-judgment'
    assert 'Decision: use SQLite' in history['attached_evidence'][0]['payload']['evidence']
    assert invoke('work', 'close', wid, '--reason', 'Completed', *option).exit_code == 0
    assert invoke('work', 'resume', wid, *option).exit_code != 0
    handoff = json.loads(invoke('work', 'handoff', wid, *option).stdout)
    assert handoff['works'][0]['work']['status'] == 'closed'
    context = json.loads(invoke('context', *option).stdout)
    assert not context['works'] and context['history_available']['failed_checkpoints'] == 1
    historical = json.loads(invoke('context', '--history', *option).stdout)['history']
    assert historical['attached_evidence'][0]['payload']['evidence'] == 'Decision: use SQLite'
    assert invoke('work', 'handoff', 'not-a-uuid', *option).exit_code != 0


def test_git_capture_and_failure_are_atomic(root):
    option = ('--project', str(root))
    wid = invoke('work', 'open', 'Git capture', *option).stdout.strip().split()[-1]
    args = ('work', 'checkpoint', wid, '--progress', 'doing', '--verification', 'not-run', '--scope', 'none', '--capture-git', *option)
    # 没有 Git 仓库时不得写入成功的检查点。
    assert invoke(*args).exit_code != 0
    assert len(WorkService(root).store.events()) == 1
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    (root / 'note.txt').write_text('pending')
    result = invoke(*args)
    assert result.exit_code == 0, result.output
    data = json.loads(invoke('work', 'resume', wid, *option).stdout)
    assert 'note.txt' in data['works'][0]['last_checkpoint']['payload']['evidence'][0]


def test_codex_entry_and_missing_work(root):
    existing = root / 'AGENTS.md'
    existing.write_text('Keep this entry')
    result = invoke('codex-entry')
    assert result.exit_code == 0 and 'repofoundry work checkpoint' in result.stdout
    assert 'repofoundry plugins resolve-work' in result.stdout
    assert 'repofoundry report handoff' in result.stdout
    assert existing.read_text() == 'Keep this entry'
    assert invoke('work', 'resume', '00000000-0000-0000-0000-000000000001', '--project', str(root)).exit_code != 0
    assert not json.loads(invoke('context', '--project', str(root)).stdout)['works']


def test_new_process_recovery_never_executes_recorded_text(root):
    import sys

    command = str(Path(sys.executable).parent / 'repofoundry')
    options = ['--project', str(root)]
    def run(*args):
        return subprocess.run([command, *args, *options], capture_output=True, text=True, check=True)
    opened = run('work', 'open', 'Process recovery')
    wid = opened.stdout.strip().split()[-1]
    marker = root / 'should-not-exist'
    run('work', 'evidence', wid, '--text', f'touch {marker}', '--kind', 'agent-inference')
    restored = json.loads(run('work', 'resume', wid, '--history').stdout)
    assert restored['history']['attached_evidence'][0]['assertion_kind'] == 'agent-inference'
    assert not marker.exists()


def test_checkpoint_without_evidence_and_invalid_classification(root):
    option = ('--project', str(root))
    wid = invoke('work', 'open', 'Validation', *option).stdout.strip().split()[-1]
    no_evidence = invoke('work', 'checkpoint', wid, '--progress', 'working', '--verification', 'unknown', '--scope', 'unknown', *option)
    assert no_evidence.exit_code != 0
    bad_kind = invoke('work', 'evidence', wid, '--text', 'note', '--kind', 'unverified-type', *option)
    assert bad_kind.exit_code != 0
    assert len(WorkService(root).store.events()) == 1


def test_history_scope_and_current_evidence_are_separate(root):
    option = ('--project', str(root))
    first = invoke('work', 'open', 'First', *option).stdout.strip().split()[-1]
    second = invoke('work', 'open', 'Second', *option).stdout.strip().split()[-1]
    assert invoke('work', 'evidence', first, '--text', 'Past decision', *option).exit_code == 0
    assert invoke('work', 'evidence', second, '--text', 'Other decision', *option).exit_code == 0
    current = json.loads(invoke('work', 'resume', first, *option).stdout)
    assert current['works'][0]['work']['evidence'] == []
    assert current['history_available']['attached_evidence'] == 1
    assert 'history' not in current
    selected = json.loads(invoke('work', 'resume', first, '--history', *option).stdout)
    assert [e['payload']['evidence'] for e in selected['history']['attached_evidence']] == ['Past decision']
    all_history = json.loads(invoke('context', '--history', *option).stdout)
    assert len(all_history['history']['attached_evidence']) == 2
