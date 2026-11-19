"""验证 M3 查询、离线报告、证据链接与失败场景。"""
import json
from html.parser import HTMLParser
from uuid import uuid4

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


def invoke(root, *args):
    return CliRunner().invoke(app, [*args, '--project', str(root)])


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.anchors = []
        self.external_assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'a' and attrs.get('href', '').startswith('#'):
            self.anchors.append(attrs['href'][1:])
        if tag in ('link', 'script', 'img'):
            self.external_assets.append(tag)


def test_history_filters_and_readonly_missing_store(root):
    assert invoke(root, 'history').exit_code != 0
    assert not (root / '.foundation/events.sqlite3').exists()
    service = WorkService(root)
    work = uuid4()
    first = service.record(work, 'WorkOpened', {'title': 'One'})
    second = service.record(work, 'EvidenceAttached', {'evidence': 'Decision'}, assertion_kind='agent-inference')
    service.record(uuid4(), 'WorkOpened', {'title': 'Two'})
    result = invoke(root, 'history', '--work', str(work), '--type', 'EvidenceAttached', '--kind', 'agent-inference')
    assert result.exit_code == 0, result.output
    assert [e['event_id'] for e in json.loads(result.stdout)] == [str(second.event_id)]
    assert [e['event_id'] for e in json.loads(invoke(root, 'history', '--work', str(work)).stdout)] == [str(first.event_id), str(second.event_id)]
    for args in [('--type', 'unknown'), ('--kind', 'unknown'), ('--work', str(uuid4()))]:
        assert invoke(root, 'history', *args).exit_code != 0


def test_reports_escape_evidence_link_and_preserve_files(root, tmp_path):
    service = WorkService(root)
    work = uuid4()
    service.record(work, 'WorkOpened', {'title': '<script>alert(1)</script>'})
    service.record(work, 'CheckpointRecorded', {'status': 'open', 'progress': '<img src=x onerror=alert(1)>', 'verification_status': 'failed', 'verification_scope': 'tests', 'evidence': ['log <unsafe>'], 'unresolved': ['Fix <bug>']})
    attached = service.record(work, 'EvidenceAttached', {'evidence': 'Decision: <script>bad()</script>'}, assertion_kind='human-judgment')
    for kind in ('timeline', 'review'):
        output = tmp_path / (kind + '.html')
        result = invoke(root, 'report', kind, '--output', str(output), '--work', str(work))
        assert result.exit_code == 0, result.output
        html = output.read_text(encoding='utf-8')
        assert '<script>' not in html and '<img src=' not in html
        assert '&lt;script&gt;' in html and 'prefers-color-scheme:dark' in html and '@media print' in html
        assert str(attached.event_id) in html
        parsed = Links()
        parsed.feed(html)
        assert not parsed.external_assets
        assert set(parsed.anchors) <= parsed.ids
        assert invoke(root, 'report', kind, '--output', str(output)).exit_code != 0
        assert output.read_text(encoding='utf-8') == html
    review = (tmp_path / 'review.html').read_text(encoding='utf-8')
    assert '历史失败' in review and '未解决事项' in review and '结论与推断' in review
    assert 'Fix &lt;bug&gt;' in review
    assert invoke(root, 'report', 'review', '--output', str(tmp_path / 'missing.html'), '--work', str(uuid4())).exit_code != 0
    assert not (tmp_path / 'missing.html').exists()


def test_empty_event_store_report(root, tmp_path):
    service = WorkService(root)
    db = service.store.connect()
    db.close()
    output = tmp_path / 'empty.html'
    assert invoke(root, 'report', 'review', '--output', str(output)).exit_code == 0
    assert '没有事件' in output.read_text(encoding='utf-8')


def test_history_batches_and_report_scope(root, tmp_path):
    service = WorkService(root)
    work = uuid4()
    service.record(work, 'WorkOpened', {'title': 'Batch'})
    for index in range(51):
        service.record(work, 'EvidenceAttached', {'evidence': f'item {index}'})
    first = json.loads(invoke(root, 'history', '--work', str(work)).stdout)
    assert (first['total'], first['returned'], first['remaining'], first['next_offset']) == (52, 50, 2, 50)
    second = json.loads(invoke(root, 'history', '--work', str(work), '--offset', '50').stdout)
    assert second['returned'] == 2 and second['remaining'] == 0
    assert len({e['event_id'] for e in first['events'] + second['events']}) == 52
    context = json.loads(invoke(root, 'work', 'handoff', str(work), '--history').stdout)
    assert not context['history_included'] and 'history_guidance' in context and 'history' not in context
    assert invoke(root, 'history', '--offset', '-1').exit_code != 0
    assert invoke(root, 'history', '--offset', '52').exit_code != 0
    output = tmp_path / 'large.html'
    assert invoke(root, 'report', 'review', '--output', str(output), '--work', str(work)).exit_code != 0
    assert not output.exists()


def test_oversized_event_can_be_read_explicitly(root, tmp_path):
    service = WorkService(root)
    work = uuid4()
    service.record(work, 'WorkOpened', {'title': 'Large evidence'})
    event = service.record(work, 'EvidenceAttached', {'evidence': 'x' * 40000})
    result = json.loads(invoke(root, 'history', '--work', str(work)).stdout)
    assert result['events'][1]['event_id'] == str(event.event_id)
    assert 'omitted' in result['events'][1]
    full = json.loads(invoke(root, 'history', '--event', str(event.event_id)).stdout)
    assert full[0]['payload']['evidence'] == 'x' * 40000
    assert invoke(root, 'history', '--event', str(uuid4())).exit_code != 0
    output = tmp_path / 'large.html'
    assert invoke(root, 'report', 'timeline', '--output', str(output)).exit_code != 0
    assert not output.exists()


def test_history_paginates_by_bytes_without_truncating_events(root):
    service = WorkService(root)
    work = uuid4()
    service.record(work, 'WorkOpened', {'title': 'Byte budget'})
    for index in range(4):
        service.record(work, 'EvidenceAttached', {'evidence': str(index) * 12000})
    first = json.loads(invoke(root, 'history', '--work', str(work)).stdout)
    assert first['remaining'] > 0 and first['returned'] < 5
    second = json.loads(invoke(root, 'history', '--work', str(work), '--offset', str(first['next_offset'])).stdout)
    all_events = first['events'] + second['events']
    assert len(all_events) == 5
    assert [len(e['payload']['evidence']) for e in all_events[1:]] == [12000] * 4
