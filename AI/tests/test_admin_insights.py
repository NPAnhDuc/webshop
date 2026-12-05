import importlib
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

DB = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'


@pytest.fixture(scope='module')
def insights():
    from shopbot.admin_insights import build_insights
    return build_insights(DB)


def test_trend_matches_the_ledger_and_covers_every_month(insights):
    assert insights['status'] == 'ok'
    assert insights['period'] == {'start_inclusive': '2025-10-01', 'end_exclusive': '2026-10-01'}
    rows = insights['trend']['rows']
    assert [r['month'] for r in rows][:2] == ['2025-10', '2025-11'] and len(rows) == 12
    with sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True) as con:
        revenue, cost = con.execute('SELECT SUM(revenue), SUM(cost) FROM financial_ledger').fetchone()
        orders = con.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    assert sum(r['revenue'] for r in rows) == revenue
    assert sum(r['gross_profit'] for r in rows) == revenue - cost
    assert sum(r['orders'] for r in rows) == orders


def test_segments_and_rules_match_the_agent_tools(insights, tmp_path):
    from shopbot.analytics_agent import make_tools
    tools = {t.name: t for group in make_tools(DB, tmp_path).values() for t in group}
    segments = json.loads(tools['customer_segments'].invoke({}))
    assert insights['segments']['customers'] == segments['customers'] == 787
    assert insights['segments']['selected_k'] == segments['selected_k'] == 6
    assert insights['segments']['clusters'] == segments['clusters']
    assert sum(c['customers'] for c in insights['segments']['clusters']) == 787
    rules = json.loads(tools['basket_rules'].invoke({'level': 'category'}))
    assert insights['basket_rules']['transactions'] == rules['transactions']
    assert len(insights['basket_rules']['rules']) == rules['rules_found'] == 7
    first = insights['basket_rules']['rules'][0]
    assert {k: first[k] for k in ('antecedent', 'consequent', 'lift', 'quarterly_check')} == \
           {k: rules['rules'][0][k] for k in ('antecedent', 'consequent', 'lift', 'quarterly_check')}
    assert 'không phải quan hệ nhân quả' in insights['basket_rules']['caveat'] and 'mô phỏng' in insights['note']


def test_result_is_cached_per_database_version(insights):
    from shopbot.admin_insights import build_insights
    assert build_insights(DB) is insights


def test_endpoint_needs_the_admin_key(monkeypatch, insights):
    monkeypatch.setenv('AI_INTERNAL_KEY', 'test-internal-key')
    import api_server
    api_server = importlib.reload(api_server)
    monkeypatch.setattr(api_server, 'get_engine', lambda: None)
    monkeypatch.setattr(api_server, 'db_path', DB)
    client = TestClient(api_server.app)
    assert client.get('/api/admin/insights').status_code == 401
    response = client.get('/api/admin/insights', headers={'X-Internal-Key': 'test-internal-key'})
    assert response.status_code == 200 and response.json()['data']['segments']['selected_k'] == 6
