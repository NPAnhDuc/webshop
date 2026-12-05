"""Offline checks for the demo bridge; never access datasets or credentials."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

spec = importlib.util.spec_from_file_location('demo_supervisor', Path(__file__).parents[1] / 'scripts/demo_supervisor.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def test_child_credentials_are_scoped():
    original = {'RENDER_API_KEY': 'private', 'KAGGLE_API_TOKEN': 'private', 'AI_INTERNAL_KEY': 'old', 'PATH': 'runtime'}
    child = demo.child_environment(original, 'new-key')
    assert child == {'PATH': 'runtime', 'AI_INTERNAL_KEY': 'new-key', 'PYTHON_DOTENV_DISABLED': '1'}
    assert original['AI_INTERNAL_KEY'] == 'old'
    assert 'AI_INTERNAL_KEY' not in demo.child_environment(original)


@pytest.mark.parametrize('text,expected', [
    ('Created https://a-b.trycloudflare.com now', 'https://a-b.trycloudflare.com'),
    ('https://example.com', None), ('no URL', None)])
def test_parse_tunnel(text, expected):
    assert demo.tunnel_url(text) == expected


@pytest.mark.parametrize('status', sorted(demo.TRANSITIONAL))
def test_refuses_competing_deployment(status):
    with pytest.raises(demo.RetryLater):
        demo.live_commit([{'deploy': {'status': status}}, {'deploy': {'status': 'live', 'commit': {'id': 'old'}}}])


def test_pins_live_commit_even_after_failed_deploy():
    assert demo.live_commit([{'deploy': {'status': 'build_failed'}}, {'deploy': {'status': 'live', 'commit': {'id': 'live-sha'}}}]) == 'live-sha'


def test_render_updates_only_two_variables_and_same_commit():
    session = Mock()
    session.headers = {}
    def response(method, url, **kwargs):
        if url.endswith('?limit=20'): data = [{'deploy': {'status': 'live', 'commit': {'id': 'same-sha'}}}]
        elif method == 'POST': data = {'id': 'deployment'}
        elif url.endswith('/deployment'): data = {'status': 'live'}
        else: data = {}
        return SimpleNamespace(ok=True, json=lambda: data)
    session.request.side_effect = response
    result = demo.RenderClient('test-key', 'srv-test', session=session).configure('https://new.trycloudflare.com', 'internal-test')
    assert result == {'deploy_id': 'deployment', 'commit': 'same-sha'}
    calls = session.request.call_args_list
    assert [call.args[1].split('/env-vars/')[-1] for call in calls if call.args[0] == 'PUT'] == ['AI_SERVICE_URL', 'AI_INTERNAL_KEY']
    post = next(call for call in calls if call.args[0] == 'POST')
    assert post.kwargs['json'] == {'commitId': 'same-sha', 'clearCache': 'do_not_clear'}
    assert not any('/env-vars' in call.args[1] and call.args[0] == 'GET' for call in calls)


def test_render_error_does_not_echo_body_or_key():
    session = Mock();session.headers = {}
    session.request.return_value = SimpleNamespace(ok=False, status_code=401, text='secret body')
    with pytest.raises(RuntimeError, match='^Render HTTP 401$'):
        demo.RenderClient('test-key', 'srv-test', session=session).configure('url', 'key')


def supervisor(tmp_path, monkeypatch):
    s = demo.Supervisor(tmp_path, Mock(), 'https://backend.test')
    s.api = Mock();s.api.pid = 123;s.api.poll.return_value = None
    s.cf = Mock();s.cf.poll.return_value = None
    s.internal_key = 'memory-only-test';s.url = 'https://new.trycloudflare.com';s.public_ready = True
    s.last_warm = demo.time.monotonic()
    monkeypatch.setattr(s, 'api_ready', lambda: True)
    monkeypatch.setattr(demo.requests, 'get', lambda *a, **k: SimpleNamespace(json=lambda: {'online': True, 'url': s.url}))
    return s


def test_healthy_poll_does_not_redeploy(tmp_path, monkeypatch):
    s = supervisor(tmp_path, monkeypatch)
    s.step();s.step()
    s.renderer.configure.assert_not_called()
    saved = json.loads((s.runtime / 'state.json').read_text())
    assert saved['online'] is True
    assert s.internal_key not in json.dumps(saved)


def test_pending_public_tunnel_is_verified_before_render(tmp_path, monkeypatch):
    s = supervisor(tmp_path, monkeypatch);s.public_ready = False;s.pending = True
    monkeypatch.setattr(demo, 'public_health', lambda _: False)
    with pytest.raises(demo.RetryLater):s.step()
    s.renderer.configure.assert_not_called()
    monkeypatch.setattr(demo, 'public_health', lambda _: True)
    s.renderer.configure.return_value = {'deploy_id': 'test', 'commit': 'same'}
    s.step()
    s.renderer.configure.assert_called_once_with(s.url, s.internal_key)
    assert s.public_ready and not s.pending


def test_dead_tunnel_signals(tmp_path, monkeypatch):
    s = supervisor(tmp_path, monkeypatch)
    assert not s.tunnel_dead()
    s.remote_failures = 3
    assert s.tunnel_dead()
    s.remote_failures = 0;s.cf_log = tmp_path / 'tunnel.log'
    s.cf_log.write_text('Unauthorized: Tunnel not found')
    assert s.tunnel_dead()


def test_recovery_state_cannot_keep_stale_online_flag(tmp_path, monkeypatch):
    s = supervisor(tmp_path, monkeypatch)
    s.save('online', online=True)
    s.save('tunnel_starting', cloudflared_pid=123)
    assert json.loads((s.runtime / 'state.json').read_text())['online'] is False


def test_api_key_change_stays_pending_after_warmup_error(tmp_path, monkeypatch):
    s = supervisor(tmp_path, monkeypatch)
    monkeypatch.setattr(s, 'stop', lambda _: None)
    monkeypatch.setattr(s, 'spawn', lambda *a: s.api)
    monkeypatch.setattr(s, 'warm_model', Mock(side_effect=RuntimeError('cold model')))
    with pytest.raises(RuntimeError, match='cold model'):s.start_api()
    assert s.pending


def test_public_health_preserves_tls_verification(monkeypatch):
    monkeypatch.setattr(demo.requests, 'get', lambda *a, **k: SimpleNamespace(json=lambda: {'Answer': [{'type': 1, 'data': '1.2.3.4'}]}))
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout=b'{"status":"healthy","engineLoaded":true}'))
    monkeypatch.setattr(demo.subprocess, 'run', run)
    assert demo.public_health('https://new.trycloudflare.com')
    args = run.call_args.args[0]
    assert '--resolve' in args and 'new.trycloudflare.com:443:1.2.3.4' in args
    assert '--insecure' not in args and '-k' not in args
    assert not demo.public_health('https://other.test')
