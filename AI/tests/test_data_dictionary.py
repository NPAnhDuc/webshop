"""The data dictionary must describe every column of shop.sqlite, and the relations it states must hold."""
import re
import sqlite3
from pathlib import Path

import pytest

SCENARIO = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1'
DB = SCENARIO / 'shop.sqlite'
DICTIONARY = SCENARIO / 'DATA_DICTIONARY.md'


@pytest.fixture(scope='module')
def con():
    with sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True) as c:
        yield c


def test_every_column_is_described_and_nothing_else(con):
    described = set(re.findall(r'^\| `(\w+\.\w+)` \|', DICTIONARY.read_text(encoding='utf-8'), re.M))
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    actual = {f'{t}.{c[1]}' for t in tables for c in con.execute(f'PRAGMA table_info({t})')}
    assert described == actual, (sorted(actual - described), sorted(described - actual))


@pytest.mark.parametrize('sql', [
    'SELECT COUNT(*)=SUM(revenue=list_price-discount) FROM order_items',
    "SELECT COUNT(*)=SUM(id IN (SELECT id FROM order_items)) FROM financial_ledger WHERE kind='sale'",
    "SELECT COUNT(*)=SUM(id IN (SELECT id FROM returns)) FROM financial_ledger WHERE kind='return'",
    'SELECT COUNT(*)=SUM(l.day=o.day) FROM financial_ledger l JOIN order_items i ON i.id=l.id JOIN orders o ON o.id=i.order_id',
    'SELECT COUNT(*)=SUM(-l.revenue=r.refund AND -l.cost=r.cost_reversal) FROM financial_ledger l JOIN returns r ON r.id=l.id',
    'SELECT COUNT(*)=SUM(cost_reversal=0) FROM returns WHERE restock=0',
    "SELECT (SELECT COUNT(*) FROM returns WHERE restock=1)=(SELECT COUNT(*) FROM inventory_moves WHERE kind='return')",
    "SELECT COUNT(*)=SUM(p.stock=d.quantity) FROM products p JOIN inventory_daily d ON d.sku=p.sku AND d.day='2026-09-30'",
    "SELECT COUNT(*)=SUM(d.quantity=(SELECT SUM(delta) FROM inventory_moves m WHERE m.sku=d.sku AND m.day<=d.day)) FROM inventory_daily d WHERE d.day IN ('2025-12-31','2026-06-30')",
    'SELECT COUNT(*)=0 FROM orders WHERE customer_id IS NULL',
    "SELECT COUNT(*)=SUM(category='campaign_marketing') FROM operating_expenses WHERE campaign_id IS NOT NULL",
    'SELECT COUNT(*)=SUM(o.day BETWEEN c.start AND c.end) FROM orders o JOIN campaigns c ON c.id=o.campaign_id',
    '''SELECT (SELECT COUNT(*) FROM purchase_lines)-(SELECT COUNT(*) FROM receipts)=3''',
])
def test_stated_relations_hold(con, sql):
    assert con.execute(sql).fetchone()[0] == 1
