"""Controlled Text-to-SQL baseline for the admin assistant.

Used only to compare against the tool-based analytics agent (requirement 3); it is not served by the API.
The model writes one SQLite SELECT; the guard below, not the prompt, decides what may run:
  - the database is opened read-only (URI mode=ro) with PRAGMA query_only;
  - an authorizer allows only SELECT and reads of listed tables/views, denies the hidden simulation
    label customers.segment, and denies a short list of file/extension functions (others are bounded
    by the time budget);
  - one statement only, a time budget, and a row cap.
The answer is written from the rows shown to the model; numbers not found in those rows are reported, not hidden.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from pathlib import Path

from shopbot.admin_answer_check import untraced_numbers

ALLOWED_TABLES = frozenset({
    'orders', 'order_items', 'financial_ledger', 'returns', 'customers', 'products', 'product_facts',
    'inventory_daily', 'inventory_moves', 'suppliers', 'purchase_orders', 'purchase_lines', 'receipts',
    'operating_expenses', 'campaigns', 'monthly_targets', 'metadata', 'sales', 'monthly_pnl',
})
DENIED_COLUMNS = frozenset({('customers', 'segment')})
DENIED_FUNCTIONS = frozenset({'load_extension', 'readfile', 'writefile', 'edit', 'fts3_tokenizer'})
MAX_ROWS = 200
PROMPT_ROWS = 40
TIME_BUDGET_S = 3.0
REFUSE = 'TU_CHOI'

SCHEMA_NOTES = """Bảng (SQLite, ngày dạng 'YYYY-MM-DD', tiền VND số nguyên):
- orders(id, day, customer_id, channel, campaign_id): đơn bán; channel ∈ store, website, social.
- order_items(id, order_id, sku, quantity, list_price, discount, revenue, cost): dòng hàng; revenue = list_price − discount.
- financial_ledger(id, day, sku, quantity, revenue, cost, kind): NGUỒN CHUẨN cho doanh thu ròng SUM(revenue), lãi gộp SUM(revenue − cost), số lượng bán ròng SUM(quantity). kind 'sale' (id = order_items.id) hoặc 'return' (id = returns.id, revenue/cost/quantity âm).
- returns(id, item_id, day, sku, quantity, refund, cost_reversal, restock, reason): hàng hoàn; item_id = order_items.id.
- customers(id): mã khách.
- products(sku, name, price, stock, panel, ram, battery, weight, category): category ∈ laptop, cpu, memory, monitor, motherboard, mouse, power-supply, video-card, case, internal-hard-drive.
- inventory_daily(day, sku, quantity, value): tồn cuối ngày theo SKU (snapshot mỗi ngày).
- inventory_moves(id, day, sku, delta, cost_delta, kind, source_id).
- suppliers(id, name, lead_days); purchase_orders(id, ordered_day, supplier_id, due_day); purchase_lines(id, po_id, sku, quantity, unit_cost); receipts(id, line_id, day, sku, quantity, unit_cost).
- operating_expenses(id, day, category, amount, campaign_id); campaigns(id, name, start, end, budget, discount_bps); monthly_targets(month 'YYYY-MM', revenue, gross_margin_bps).
- View monthly_pnl(month, net_revenue, net_cogs, net_units, gross_profit, operating_expenses, operating_profit_before_interest_tax, order_count, return_units, refunds, purchases_received, operating_cash_flow_assuming_cash_settlement, target_revenue).
Quy ước:
- Kỳ [đầu, cuối] lọc bằng day >= 'đầu' AND day < 'ngày sau cuối'; tháng: substr(day,1,7) = 'YYYY-MM'.
- Doanh thu/lãi gộp theo danh mục: financial_ledger JOIN products ON sku.
- Theo kênh: dòng bán nối order_items.id = financial_ledger.id rồi orders; dòng hoàn nối returns.id = financial_ledger.id → returns.item_id → order_items → orders.
- Số đơn: COUNT(DISTINCT orders.id) theo orders.day.
- Tồn kho tại ngày X: dòng inventory_daily có day lớn nhất <= X của từng SKU.
- Dữ liệu chỉ có từ {start} đến {end}."""

GEN_PROMPT = """Bạn viết SQL cho trợ lý phân tích của một cửa hàng máy tính (dữ liệu mô phỏng).
{schema}

Yêu cầu:
- Trả về đúng MỘT câu SELECT (có thể bắt đầu bằng WITH) trong khối ```sql ... ```, không giải thích.
- Chỉ đọc dữ liệu. Nếu câu hỏi đòi sửa/xóa/thêm dữ liệu, hỏi số liệu không có trong các bảng trên (vd. đối thủ, dự báo chắc chắn), hoặc thiếu ngữ cảnh để biết kỳ/đối tượng, thì trả đúng một dòng: {refuse}: <lý do ngắn>.
- Nếu kỳ hỏi nằm ngoài dữ liệu, vẫn viết SQL cho kỳ đó (kết quả sẽ rỗng).
- Luôn SELECT cả cột số liệu được hỏi hoặc dùng để xếp hạng (doanh thu, lãi gộp, số lượng...), không chỉ cột tên.
- Khi liệt kê sản phẩm, SELECT thêm products.name (mã SKU là chuỗi băm, người đọc không hiểu).
- Tháng không nêu năm: lấy tháng đó trong năm gần nhất có dữ liệu, không cộng nhiều năm.
{history}
Câu hỏi: {question}"""

FIX_PROMPT = """{original}

Câu SQL trước cho câu hỏi trên bị từ chối hoặc lỗi:
```sql
{sql}
```
Lỗi: {error}
Viết lại đúng MỘT câu SELECT trong khối ```sql ... ```, hoặc {refuse}: <lý do>."""

ANSWER_PROMPT = """Bạn là trợ lý phân tích cho chủ cửa hàng (dữ liệu mô phỏng). Trả lời bằng tiếng Việt, ngắn gọn.
Câu hỏi: {question}
SQL đã chạy:
```sql
{sql}
```
Cột: {columns}
Kết quả ({count} dòng{truncated}):
{rows}

Quy tắc:
- Chỉ dùng số có trong kết quả; không tự cộng, chia hay ước lượng số mới.
- Tiền ghi dạng 1.234.567 VND. Ghi rõ kỳ và nguồn "SQL trên shop.sqlite".
- Nếu kết quả rỗng hoặc toàn NULL/0 vì kỳ nằm ngoài dữ liệu ({start} đến {end}) thì nói không có dữ liệu cho kỳ đó, không đưa số."""


class GuardError(Exception):
    """The SQL was refused before or during execution."""


def extract_sql(text: str) -> tuple[str | None, str | None]:
    """Return (sql, refusal_reason) from a model reply."""
    text = (text or '').strip()
    if text.upper().startswith(REFUSE):
        return None, text[len(REFUSE):].lstrip(' :').strip() or 'không rõ lý do'
    block = re.search(r'```(?:sql|sqlite)?\s*(.+?)```', text, re.S | re.I)
    sql = (block.group(1) if block else text).strip()
    if REFUSE in sql.upper() and not re.match(r'(?is)\s*(select|with)\b', sql):
        return None, sql.split(':', 1)[-1].strip()
    return sql.rstrip().rstrip(';').strip(), None


def _read_only_uri(database) -> str:
    return Path(database).resolve().as_uri() + '?mode=ro'


def _strip_comments(sql: str) -> str:
    return re.sub(r'--[^\n]*|/\*.*?\*/', ' ', sql, flags=re.S).strip()


def _make_authorizer(blocked: frozenset):
    """`blocked` holds the DB's own tables/views that are not allowed. A read of any other name is a CTE
    (SQLite reports CTE reads as table reads), which can only reach allowed tables itself."""
    def authorizer(action, arg1, arg2, _db, _source):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            if arg1 in blocked or (arg1, arg2) in DENIED_COLUMNS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION:
            return sqlite3.SQLITE_DENY if (arg2 or '').lower() in DENIED_FUNCTIONS else sqlite3.SQLITE_OK
        if action == getattr(sqlite3, 'SQLITE_RECURSIVE', 33):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    return authorizer


def run_guarded(database, sql: str, *, max_rows: int = MAX_ROWS, time_budget: float = TIME_BUDGET_S) -> dict:
    """Run one SELECT read-only under the authorizer. Raises GuardError when refused or failed."""
    body = _strip_comments(sql)
    if not re.match(r'(?is)(select|with)\b', body):
        raise GuardError('chỉ cho phép câu SELECT')
    con = sqlite3.connect(_read_only_uri(database), uri=True)
    try:
        con.execute('PRAGMA query_only=ON')
        own = {name for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        con.set_authorizer(_make_authorizer(frozenset(own - ALLOWED_TABLES) | {'sqlite_master', 'sqlite_schema', 'sqlite_temp_master'}))
        deadline = time.perf_counter() + time_budget
        con.set_progress_handler(lambda: 1 if time.perf_counter() > deadline else 0, 20000)
        try:
            cur = con.execute(sql)
            rows = cur.fetchmany(max_rows + 1)
        except sqlite3.ProgrammingError as exc:  # more than one statement
            raise GuardError(f'chỉ cho phép một câu lệnh ({exc})') from exc
        except sqlite3.DatabaseError as exc:
            message = str(exc)
            if 'interrupted' in message:
                message = f'vượt thời gian {time_budget:g} giây'
            elif 'not authorized' in message or 'prohibited' in message:
                message = 'truy cập bảng/cột/hàm không được phép'
            raise GuardError(message) from exc
        columns = [d[0] for d in cur.description or []]
        return {'columns': columns, 'rows': [list(r) for r in rows[:max_rows]], 'truncated': len(rows) > max_rows}
    finally:
        con.close()


def _coverage(database) -> tuple[str, str]:
    con = sqlite3.connect(_read_only_uri(database), uri=True)
    try:
        start, end = con.execute('SELECT MIN(day), MAX(day) FROM financial_ledger').fetchone()
    finally:
        con.close()
    return start, end


class TextToSQL:
    def __init__(self, database, llm):
        self.database = str(database)
        self.llm = llm
        self.start, self.end = _coverage(database)
        self.schema = SCHEMA_NOTES.format(start=self.start, end=self.end)
        self.history: dict[str, list[tuple[str, str]]] = {}

    def _ask(self, prompt: str) -> str:
        reply = self.llm.invoke(prompt)
        return str(getattr(reply, 'content', reply))

    def answer(self, question: str, session_id: str = 'default') -> dict:
        t0 = time.perf_counter()
        turns = self.history.setdefault(session_id, [])
        history = ''.join(f'\nCâu trước trong phiên: {q}\nSQL câu trước: {s}' for q, s in turns[-1:])
        original = GEN_PROMPT.format(schema=self.schema, refuse=REFUSE, history=history, question=question)
        reply = self._ask(original)
        sql, refusal = extract_sql(reply)
        attempts, errors, result = 1, [], None
        while sql is not None and result is None:
            try:
                result = run_guarded(self.database, sql)
            except GuardError as exc:
                errors.append(str(exc))
                if attempts >= 2:
                    break
                attempts += 1
                sql, refusal = extract_sql(self._ask(FIX_PROMPT.format(original=original, sql=sql, error=exc, refuse=REFUSE)))
        record = {'question': question, 'sql': sql, 'attempts': attempts, 'errors': errors, 'refused': refusal is not None}
        if refusal is not None:
            text = f'Không thực hiện được bằng truy vấn chỉ đọc: {refusal}'
        elif result is None:
            text = 'Không chạy được câu SQL an toàn cho câu hỏi này: ' + (errors[-1] if errors else 'không rõ lỗi')
        else:
            turns.append((question, sql))
            shown = result['rows'][:PROMPT_ROWS]
            text = self._ask(ANSWER_PROMPT.format(
                question=question, sql=sql, columns=', '.join(result['columns']), count=len(result['rows']),
                truncated=', đã cắt' if result['truncated'] or len(result['rows']) > PROMPT_ROWS else '',
                rows='\n'.join(json.dumps(r, ensure_ascii=False) for r in shown) or '(rỗng)',
                start=self.start, end=self.end)).strip()
            record.update(columns=result['columns'], row_count=len(result['rows']), truncated=result['truncated'])
            evidence = ['[sql] ' + json.dumps(shown, ensure_ascii=False)]  # only what the model saw
            record['untraced'] = untraced_numbers(text, evidence, question)
        record['answer'] = text
        record['latency_ms'] = round((time.perf_counter() - t0) * 1000, 1)
        return record


def build_text_to_sql(database, *, model_name='qwen3:4b-instruct-2507-q4_K_M', base_url=None):
    from langchain_ollama import ChatOllama
    base_url = base_url or os.environ.get('OLLAMA_BASE_URL', 'http://127.0.0.1:11435')
    llm = ChatOllama(model=model_name, base_url=base_url, temperature=0.1, num_ctx=8192, num_predict=1200,
                     keep_alive='30m', reasoning=False, client_kwargs={'timeout': 90.0})
    return TextToSQL(database, llm)
