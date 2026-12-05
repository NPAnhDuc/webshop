"""Serve the admin analytics LangGraph agent to /api/chat/admin.

The graph is built once, on first use. Each admin sessionId gets its own LangGraph thread; a
request without sessionId uses a throwaway thread so nothing carries over. Charts reach the web
as a ChartSpec whose rows are recomputed by the deterministic sales tool from the arguments the
agent used, never copied from model text.
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path

import requests

from . import admin_sales_tools as sales
from .admin_answer_check import untraced_numbers

METRIC_LABELS = {'revenue': 'Doanh thu', 'gross_profit': 'Lãi gộp', 'units': 'Số lượng bán', 'orders': 'Số đơn'}
GROUP_LABELS = {'month': 'Tháng', 'sku': 'SKU', 'category': 'Danh mục', 'channel': 'Kênh'}
CHART_TOOLS = ('plot_chart', 'query_sales')


class AgentUnavailable(RuntimeError):
    """The model server cannot answer; the caller may fall back to another engine."""


def chart_spec(database, call: dict) -> dict | None:
    """ChartSpec (backend/src/types ChartSpec) for a successful plot_chart/query_sales call."""
    if call.get('error') or call.get('tool') not in CHART_TOOLS:
        return None
    args = call.get('arguments') or {}
    metric, group_by, start, end = (args.get(k) for k in ('metric', 'group_by', 'start', 'end'))
    try:
        result = sales.query_sales(database, metric, group_by, start, end,
                                   category=args.get('category'), channel=args.get('channel'), limit=500)
    except (ValueError, TypeError):
        return None
    rows = result['rows']
    if len(rows) < 2:
        return None  # one bar says nothing the text does not
    if group_by == 'month':
        rows = sorted(rows, key=lambda row: row['group_value'])
    kind = args.get('chart_type') or ('line' if group_by == 'month' else 'bar')
    label = METRIC_LABELS.get(metric, metric)
    filters = {'start': start, 'end_exclusive': end}
    filters.update({k: args[k] for k in ('category', 'channel') if args.get(k)})
    return dict(
        chart_id=f'admin-agent-{metric}-{group_by}-{start}-{end}',
        type=kind,
        title=f'{label} theo {GROUP_LABELS.get(group_by, group_by).lower()}, {start} đến trước {end}',
        x=dict(field='group', label=GROUP_LABELS.get(group_by, group_by)),
        y=dict(label=label + (' (VND)' if metric in ('revenue', 'gross_profit') else ''),
               format='currency' if metric in ('revenue', 'gross_profit') else 'number'),
        data=[dict(group=str(row['group_value']), value=row['value']) for row in rows],
        series=[dict(name=label, field='value', style='solid')],
        filters=filters,
        sources=[dict(type='table', name='financial_ledger')],
        pinnable=True,
    )


class AdminAgentService:
    def __init__(self, database, chart_directory, *, model: str, base_url: str,
                 ttl: float = 1800.0, limit: int = 500, builder=None):
        self.database = str(Path(database).resolve())
        self.chart_directory = str(Path(chart_directory).resolve())
        self.model, self.base_url = model, base_url.rstrip('/')
        self.ttl, self.limit = ttl, limit
        self._builder = builder
        self._graph = None
        self._threads: dict[str, float] = {}
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls, database):
        root = Path(__file__).resolve().parents[1]
        return cls(database, root / 'runtime' / 'admin-agent-charts',
                   model=os.getenv('ADMIN_AGENT_MODEL', os.getenv('OLLAMA_MODEL', 'qwen3:4b-instruct-2507-q4_K_M')),
                   base_url=os.getenv('OLLAMA_BASE_URL', 'http://127.0.0.1:11435'),
                   ttl=float(os.getenv('AI_SESSION_TTL', '1800')))

    def graph(self):
        with self._lock:
            if self._graph is None:
                if self._builder is not None:
                    self._graph = self._builder()
                else:
                    from .analytics_agent import build_analytics_graph
                    self._graph = build_analytics_graph(self.database, self.chart_directory,
                                                        model_name=self.model, base_url=self.base_url)
            return self._graph

    def _check_model_server(self):
        if self._builder is not None:
            return
        try:
            requests.get(self.base_url + '/api/tags', timeout=5).raise_for_status()
        except requests.RequestException as exc:
            raise AgentUnavailable('model server unreachable') from exc

    def _thread(self, session_id: str | None) -> tuple[str, bool]:
        """(thread id, keep after the turn). Expired admin threads are dropped from memory."""
        now = time.monotonic()
        graph = self.graph()
        with self._lock:
            expired = [t for t, seen in self._threads.items() if now - seen > self.ttl]
            while len(self._threads) - len(expired) >= self.limit:
                oldest = min((t for t in self._threads if t not in expired), key=self._threads.get)
                expired.append(oldest)
            for thread_id in expired:
                self._threads.pop(thread_id, None)
                _forget(graph, thread_id)
            if session_id is None:
                return 'admin-once-' + uuid.uuid4().hex, False
            thread_id = 'admin:' + session_id
            self._threads[thread_id] = now
            return thread_id, True

    def answer(self, question: str, session_id: str | None) -> dict:
        from .analytics_agent import invoke_analytics

        self._check_model_server()
        graph = self.graph()
        thread_id, keep = self._thread(session_id)
        started = time.perf_counter()
        try:
            try:
                output = invoke_analytics(graph, question, thread_id=thread_id)
            except Exception as exc:
                if not _is_connection_error(exc):
                    raise
                # One retry: on a low-memory machine Ollama sometimes drops a request while it
                # reloads the model. A second failure goes to the old engine as before.
                time.sleep(3)
                try:
                    output = invoke_analytics(graph, question, thread_id=thread_id)
                except Exception as again:
                    if _is_connection_error(again):
                        raise AgentUnavailable('model server failed during the turn') from again
                    raise
        finally:
            if not keep:
                _forget(graph, thread_id)
        calls = output.get('executed_calls', [])
        spec = next((s for s in (chart_spec(self.database, c) for c in reversed(calls)) if s), None)
        tools = [c['tool'] for c in calls if not c.get('error')]
        insight = str(output.get('answer', ''))
        untraced = untraced_numbers(insight, output.get('tool_results', []), question)
        if untraced:
            insight += ('\n\nLưu ý: chưa đối chiếu được các số sau với kết quả công cụ: ' + ', '.join(untraced[:8])
                        + '. Admin vui lòng kiểm tra lại trước khi dùng.')
        return dict(
            thoughtSummary='Trợ lý phân tích (LangGraph): ' + (', '.join(dict.fromkeys(tools)) or 'không có công cụ nào trả dữ liệu'),
            insight=insight,
            chartSpec=spec,
            analysis=dict(engine='analytics_agent', group=output.get('group'), steps=output.get('steps'),
                          errors=output.get('errors'), tool_calls=calls, untraced_numbers=untraced,
                          latency_ms=round((time.perf_counter() - started) * 1000)),
            sources=[_source(result) for result in output.get('tool_results', [])],
        )


def _source(result: str) -> dict:
    """Name and period of a tool result, without its rows."""
    text = result.split('] ', 1)[1] if result.startswith('[Kỳ đã dùng') else result
    try:
        data = json.loads(text)
    except ValueError:
        return dict(tool='unknown')
    return {k: data[k] for k in ('tool', 'source', 'period', 'status') if k in data}


def _forget(graph, thread_id: str):
    saver = getattr(graph, 'checkpointer', None)
    if saver is not None and hasattr(saver, 'delete_thread'):
        saver.delete_thread(thread_id)


def _is_connection_error(exc: BaseException) -> bool:
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        name = type(exc).__name__
        if isinstance(exc, (requests.ConnectionError, ConnectionError, TimeoutError)) or name in (
                'ConnectError', 'ConnectTimeout', 'ReadTimeout', 'ResponseError'):
            return True
        exc = exc.__cause__ or exc.__context__
    return False
