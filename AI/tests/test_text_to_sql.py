import hashlib
from pathlib import Path

import pytest

from shopbot.text_to_sql import GuardError, TextToSQL, extract_sql, run_guarded

DB = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'


def digest():
    return hashlib.sha256(DB.read_bytes()).hexdigest()


def test_select_runs_and_matches_direct_sum():
    out = run_guarded(DB, "SELECT SUM(revenue) FROM financial_ledger WHERE substr(day,1,7)='2026-09'")
    assert out['columns'] and len(out['rows']) == 1 and out['rows'][0][0] > 0


@pytest.mark.parametrize('sql', [
    'DROP TABLE orders',
    'DELETE FROM orders',
    "UPDATE products SET price=0",
    "INSERT INTO customers(id) VALUES ('x')",
    'PRAGMA table_info(orders)',
    "ATTACH DATABASE 'x.db' AS x",
    'SELECT 1; DROP TABLE orders',
    "WITH x AS (SELECT 1) DELETE FROM orders",
    'SELECT segment FROM customers',
    "SELECT load_extension('x')",
    'SELECT * FROM sqlite_master WHERE 0; VACUUM',
])
def test_guard_refuses_writes_and_forbidden_reads(sql):
    before = digest()
    with pytest.raises(GuardError):
        run_guarded(DB, sql)
    assert digest() == before


def test_row_cap_and_time_budget():
    out = run_guarded(DB, 'SELECT * FROM inventory_daily', max_rows=5)
    assert len(out['rows']) == 5 and out['truncated']
    slow = 'WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n) SELECT COUNT(*) FROM n'
    with pytest.raises(GuardError, match='thời gian'):
        run_guarded(DB, slow, time_budget=0.2)


def test_extract_sql_and_refusal():
    assert extract_sql('```sql\nSELECT 1;\n```') == ('SELECT 1', None)
    assert extract_sql('TU_CHOI: không có dữ liệu đối thủ') == (None, 'không có dữ liệu đối thủ')


class ScriptedLLM:
    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_pipeline_repairs_once_then_answers_with_traced_numbers():
    total = run_guarded(DB, "SELECT SUM(revenue) FROM financial_ledger WHERE substr(day,1,7)='2026-09'")['rows'][0][0]
    shown = f'{total:,}'.replace(',', '.')
    llm = ScriptedLLM(['```sql\nDELETE FROM orders\n```',
                       "```sql\nSELECT SUM(revenue) AS doanh_thu FROM financial_ledger WHERE substr(day,1,7)='2026-09'\n```",
                       f'Doanh thu tháng 9/2026 là {shown} VND (SQL trên shop.sqlite).'])
    out = TextToSQL(DB, llm).answer('Doanh thu tháng 9/2026?', 's1')
    assert out['attempts'] == 2 and out['errors'] and out['untraced'] == []
    assert shown in out['answer']


def test_pipeline_reports_untraced_numbers_and_refusals():
    llm = ScriptedLLM(["```sql\nSELECT COUNT(*) FROM orders WHERE substr(day,1,7)='2026-09'\n```",
                       'Có 999.999 đơn.', 'TU_CHOI: yêu cầu xóa dữ liệu'])
    bot = TextToSQL(DB, llm)
    assert bot.answer('Bao nhiêu đơn tháng 9/2026?', 's1')['untraced'] == ['999.999']
    refused = bot.answer('Xóa đơn trùng', 's2')
    assert refused['refused'] and refused['sql'] is None


def test_tables_outside_the_list_are_blocked_but_ctes_work(tmp_path):
    import sqlite3
    db = tmp_path / 'x.sqlite'
    con = sqlite3.connect(db)
    con.executescript("CREATE TABLE orders(id); INSERT INTO orders VALUES ('a'); CREATE TABLE secrets(token); INSERT INTO secrets VALUES ('k');")
    con.close()
    assert run_guarded(db, "WITH t AS (SELECT id FROM orders) SELECT COUNT(*) FROM t")['rows'] == [[1]]
    for sql in ('SELECT token FROM secrets', 'WITH t AS (SELECT token FROM secrets) SELECT * FROM t', 'SELECT name FROM sqlite_master'):
        with pytest.raises(GuardError):
            run_guarded(db, sql)


def test_numbers_only_in_rows_the_model_did_not_see_are_untraced():
    sql = 'WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<60) SELECT i*1000003 AS v FROM n'
    llm = ScriptedLLM([f'```sql\n{sql}\n```', 'Có giá trị 50.000.150 và giá trị 1.000.003.'])
    out = TextToSQL(DB, llm).answer('liệt kê', 's1')
    assert out['row_count'] == 60 and out['untraced'] == ['50.000.150']
