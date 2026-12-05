"""Run only offline setup validation: no token, tunnel or SCM mutation."""
import os
from pathlib import Path
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(os.name != 'nt' or not (ROOT/'runtime/ngrok/ngrok.exe').exists(), reason='Windows ngrok executable required')


def check(host):
    env = dict(os.environ)
    env.pop('NGROK_AUTHTOKEN', None)
    return subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                           '-File',str(ROOT/'install-ngrok-service.ps1'),'-Hostname',host,'-CheckOnly'],
                          capture_output=True,text=True,timeout=30,env=env)


def test_official_agent_accepts_generated_config_without_credentials():
    result = check('offline-check.ngrok-free.app')
    assert result.returncode == 0, 'Offline config validation failed'
    assert 'No tunnel or service was started' in result.stdout


@pytest.mark.parametrize('host', ['https://test.ngrok-free.app','test.ngrok-free.app/health','test.example.com'])
def test_invalid_hostname_cannot_reach_config_or_service_creation(host):
    result = check(host)
    assert result.returncode != 0
    assert 'Use the exact assigned ngrok free dev hostname' in result.stderr
