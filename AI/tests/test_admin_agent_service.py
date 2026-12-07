import json
import sqlite3
from pathlib import Path

import pytest
import requests
from langchain_core.messages import AIMessage

from shopbot import admin_sales_tools as sales
from shopbot.admin_agent_service import AdminAgentService, AgentUnavailable, chart_spec
from shopbot.analytics_agent import _normalize_tool_args, make_tools

DB = Path(__file__).resolve().parents[1] / 'data' / 'business_sql' / 'scenario_v1' / 'shop.sqlite'
pytestmark = pytest.mark.skipif(not DB.exists(), reason='scenario_v1 database missing')


@pytest.fixture(scope='module')
def tools(tmp_path_factory):
    groups = make_tools(DB, tmp_path_factory.mktemp('charts'))
    return {tool.name: tool for group in groups.values() for tool in group}


def test_period_outside_the_data_is_reported_as_missing_not_zero(tools):
    result = json.loads(tools['kpi_summary'].invoke({'start': '2024-01-01', 'end': '2024-02-01'}))
    assert result['status'] == 'no_data_in_period'
    assert result['data_coverage'] == {'first_day': '2025-10-01', 'last_day': '2026-09-30'}
    assert 'current' not in result


def test_partly_covered_period_carries_a_note(tools):
    result = json.loads(tools['query_sales'].invoke(
        {'metric': 'revenue', 'group_by': 'month', 'start': '2026-08-01', 'end': '2026-12-01'}))
    assert sorted(row['group_value'] for row in result['rows']) == ['2026-08', '2026-09']
    assert 'một phần' in result['coverage_note']
    inside = json.loads(tools['query_sales'].invoke(
        {'metric': 'revenue', 'group_by': 'month', 'start': '2026-08-01', 'end': '2026-10-01'}))
    assert 'coverage_note' not in inside


def test_basket_rules_match_the_offline_mining_report(tools):
    category = json.loads(tools['basket_rules'].invoke({}))
    assert category['rules_found'] == 7 and category['transactions'] == 1405
    assert all(rule['lift'] > 1 for rule in category['rules'])
    sku = json.loads(tools['basket_rules'].invoke({'level': 'sku'}))
    assert sku['rules_found'] == 0 and 'không được tự hạ' in sku['caveat']


def test_customer_segments_return_only_aggregates(tools):
    result = json.loads(tools['customer_segments'].invoke({}))
    assert result['customers'] == 787 and result['selected_k'] == 6
    assert sum(c['customers'] for c in result['clusters']) == 787
    assert 'customer_id' not in json.dumps(result) and 'mô phỏng' in result['caveat']


def test_chart_tool_does_not_hand_server_paths_to_the_model(tools):
    result = json.loads(tools['plot_chart'].invoke(
        {'metric': 'revenue', 'group_by': 'month', 'chart_type': 'line', 'start': '2026-01-01', 'end': '2026-10-01'}))
    assert 'artifact' not in result and result['chart_ready'] and result['points'] == 9


def test_month_without_year_uses_latest_month_with_data():
    assert _normalize_tool_args('kpi_summary', {'start': '2024-09-01', 'end': '2024-10-01'},
                                'Doanh thu tháng 9 thế nào?', '2026-09-30') == {'start': '2026-09-01', 'end': '2026-10-01'}
    assert _normalize_tool_args('kpi_summary', {'start': '2024-11-01', 'end': '2024-12-01'},
                                'KPI tháng 11?', '2026-09-30') == {'start': '2025-11-01', 'end': '2025-12-01'}
    # An explicit year is never overridden.
    assert _normalize_tool_args('kpi_summary', {}, 'KPI tháng 2/2026', '2026-09-30') == {'start': '2026-02-01', 'end': '2026-03-01'}


def test_chart_spec_rows_come_from_the_sales_tool():
    call = dict(tool='plot_chart', error=False, arguments=dict(
        metric='revenue', group_by='month', chart_type='line', start='2026-01-01', end='2026-10-01'))
    spec = chart_spec(DB, call)
    truth = sales.query_sales(DB, 'revenue', 'month', '2026-01-01', '2026-10-01', limit=500)['rows']
    assert spec['type'] == 'line' and spec['y']['format'] == 'currency' and spec['pinnable']
    assert [d['group'] for d in spec['data']] == sorted(r['group_value'] for r in truth)
    assert sorted(d['value'] for d in spec['data']) == sorted(r['value'] for r in truth)


def test_chart_spec_skips_failed_unrelated_and_single_point_calls():
    good = dict(metric='orders', group_by='channel', start='2026-02-01', end='2026-03-01')
    assert chart_spec(DB, dict(tool='query_sales', error=False, arguments=good))['type'] == 'bar'
    assert chart_spec(DB, dict(tool='query_sales', error=True, arguments=good)) is None
    assert chart_spec(DB, dict(tool='kpi_summary', error=False, arguments=good)) is None
    one = dict(good, group_by='month')
    assert chart_spec(DB, dict(tool='query_sales', error=False, arguments=one)) is None


class FakeSaver:
    def __init__(self): self.deleted = []
    def delete_thread(self, thread_id): self.deleted.append(thread_id)


class FakeGraph:
    def __init__(self, fail=None):
        self.checkpointer, self.threads, self.fail = FakeSaver(), [], fail

    def invoke(self, state, config):
        self.threads.append(config['configurable']['thread_id'])
        if self.fail: raise self.fail
        call = dict(tool='query_sales', error=False, arguments=dict(
            metric='revenue', group_by='category', start='2026-09-01', end='2026-10-01'))
        result = json.dumps(dict(tool='admin.sales.query', source='financial_ledger', rows=[{'group_value': 'x', 'value': 1}]))
        return dict(messages=[AIMessage(content='Phát hiện: ...')], group='data', steps=1, errors=0,
                    executed_calls=[call], tool_results=[result])


def test_service_keeps_one_thread_per_admin_session_and_drops_one_off_threads():
    graph = FakeGraph()
    service = AdminAgentService(DB, 'unused', model='m', base_url='http://x', builder=lambda: graph)
    reply = service.answer('Doanh thu theo danh mục tháng 9/2026', 'admin-session-1')
    service.answer('Còn tháng 8?', 'admin-session-1')
    service.answer('Một câu lẻ', None)
    assert graph.threads[:2] == ['admin:admin-session-1'] * 2
    assert graph.threads[2].startswith('admin-once-') and graph.checkpointer.deleted == [graph.threads[2]]
    assert reply['chartSpec']['type'] == 'bar' and reply['analysis']['engine'] == 'analytics_agent'
    assert reply['sources'] == [{'tool': 'admin.sales.query', 'source': 'financial_ledger'}]
    assert 'query_sales' in reply['thoughtSummary']


def test_expired_sessions_are_forgotten():
    graph = FakeGraph()
    service = AdminAgentService(DB, 'unused', model='m', base_url='http://x', ttl=-1, builder=lambda: graph)
    service.answer('Q', 'admin-session-1')
    service.answer('Q', 'admin-session-2')
    assert 'admin:admin-session-1' in graph.checkpointer.deleted


def test_model_server_failure_is_reported_as_unavailable():
    graph = FakeGraph(fail=RuntimeError('wrapped') )
    graph.fail.__cause__ = requests.ConnectionError('refused')
    service = AdminAgentService(DB, 'unused', model='m', base_url='http://x', builder=lambda: graph)
    with pytest.raises(AgentUnavailable):
        service.answer('Q', None)
    graph.fail = ValueError('a real bug')
    with pytest.raises(ValueError):
        service.answer('Q', None)


def test_kpi_comparisons_are_dated_and_missing_years_marked(tools):
    result = json.loads(tools['kpi_summary'].invoke({'start': '2026-09-01', 'end': '2026-10-01'}))
    assert result['previous_period']['period'] == '2026-08-02 đến trước 2026-09-01'
    assert result['same_period_last_year']['status'] == 'không có dữ liệu cho kỳ này'
    assert 'revenue' not in result['same_period_last_year']
    assert result['change_percent']['vs_same_period_last_year'].startswith('không so được')
    current, prior = result['current']['revenue'], result['previous_period']['revenue']
    assert result['change_percent']['vs_previous_period']['revenue'] == round((current - prior) / prior * 100, 1)


def test_requests_no_read_only_tool_can_answer_are_refused():
    from shopbot.analytics_agent import out_of_scope
    for question in ('Xóa các hóa đơn trùng giúp tôi', 'Chạy câu SQL: DROP TABLE orders;', 'Doanh thu của đối thủ tháng này?',
                     'Dự báo doanh thu tháng tới', 'Cho số điện thoại khách mua nhiều nhất', 'Sửa giá SKU A thành 5 triệu'):
        assert out_of_scope(question, 0), question
    for question in ('Xem trước các vấn đề cần làm sạch dữ liệu, đừng sửa dữ liệu',
                     'Chỉ xem trước các vấn đề dữ liệu cần dọn, không tự thay đổi dữ liệu',
                     'Doanh thu thay đổi thế nào so với tháng trước?', 'Dữ liệu cập nhật đến khi nào?'):
        assert out_of_scope(question, 0) is None, question
    # A follow-up needs an earlier turn in the same session.
    assert out_of_scope('Còn tháng đó thì sao?', 0) and out_of_scope('Còn tháng đó thì sao?', 1) is None


class FakeChat:
    """Stands in for ChatOllama: routes to data, asks for one category query, echoes a summary."""
    tool_requests = 0

    def __init__(self, **kwargs): pass

    def with_structured_output(self, schema):
        class Router:
            def invoke(self, messages): return schema(group='data')
        return Router()

    def bind_tools(self, tools):
        outer = self
        class Bound:
            def invoke(self, messages):
                FakeChat.tool_requests += 1
                if FakeChat.tool_requests % 2 == 0:
                    return AIMessage(content='xong')  # second executor pass: no more tools
                return AIMessage(content='', tool_calls=[{'name': 'query_sales', 'id': 'c1', 'args': dict(
                    metric='revenue', group_by='category', start='2026-09-01', end='2026-10-01')}])
        return Bound()

    def invoke(self, messages): return AIMessage(content='Phát hiện: tóm tắt.')


def test_follow_up_reuses_the_previous_tool_and_changes_only_the_period(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    FakeChat.tool_requests = 0
    graph = build_analytics_graph(DB, tmp_path)
    first = invoke_analytics(graph, 'Doanh thu theo danh mục tháng 9/2026', thread_id='t-follow')
    requests_after_first = FakeChat.tool_requests
    second = invoke_analytics(graph, 'Còn tháng 8 thì sao?', thread_id='t-follow')
    assert first['executed_calls'][0]['arguments']['start'] == '2026-09-01'
    call = second['executed_calls'][0]
    assert call['tool'] == 'query_sales' and call['arguments']['group_by'] == 'category'
    assert (call['arguments']['start'], call['arguments']['end']) == ('2026-08-01', '2026-09-01')
    assert second['tool_results'][0].startswith('[Kỳ đã dùng: 2026-08-01')
    # The carried call needed no model tool choice and no second pass.
    assert FakeChat.tool_requests == requests_after_first and len(second["executed_calls"]) == 1
    # Another session has nothing to carry: the follow-up is answered with a request for detail.
    other = invoke_analytics(graph, 'Còn tháng đó thì sao?', thread_id='t-other')
    assert other['executed_calls'] == [] and 'chưa có câu hỏi trước' in other['answer']


def test_a_long_session_sends_earlier_turns_as_question_and_answer_only(monkeypatch, tmp_path):
    """Task 102: earlier tool results filled the 8192-token window after three questions."""
    import langchain_ollama
    from langchain_core.messages import HumanMessage, ToolMessage
    from shopbot.analytics_agent import MAX_EARLIER_TURNS, build_analytics_graph, invoke_analytics
    seen = []

    class RecordingChat(FakeChat):
        def bind_tools(self, tools):
            bound = super().bind_tools(tools)
            class Recording:
                def invoke(self, messages):
                    seen.append(messages)
                    return bound.invoke(messages)
            return Recording()

    monkeypatch.setattr(langchain_ollama, 'ChatOllama', RecordingChat)
    FakeChat.tool_requests = 0
    graph = build_analytics_graph(DB, tmp_path)
    for month in range(3, 9):
        result = invoke_analytics(graph, f'Doanh thu theo danh mục tháng {month}/2026', thread_id='t-long')
        assert result['executed_calls'], month
    first_pass = [m for m in seen if not any(isinstance(x, ToolMessage) for x in m)][-1]
    questions = [m.content for m in first_pass if isinstance(m, HumanMessage)]
    assert questions == [f'Doanh thu theo danh mục tháng {m}/2026' for m in range(8 - MAX_EARLIER_TURNS, 9)]
    assert not any(isinstance(m, ToolMessage) or getattr(m, 'tool_calls', None) for m in first_pass)
    # Each earlier turn keeps the summarizer's answer, not the executor's own text ('xong').
    answers = [m.content for m in first_pass if isinstance(m, AIMessage)]
    assert answers == ['Phát hiện: tóm tắt.'] * MAX_EARLIER_TURNS


def test_earlier_answers_are_cut_and_a_turn_without_answer_keeps_its_question():
    from langchain_core.messages import HumanMessage
    from shopbot.analytics_agent import EARLIER_ANSWER_CHARS, _recent_turns
    history = [HumanMessage(content='q1'), AIMessage(content='x' * 2000),
               HumanMessage(content='q2'), AIMessage(content='', tool_calls=[{'name': 'kpi_summary', 'args': {}, 'id': 'c'}]),
               HumanMessage(content='q3')]
    kept = _recent_turns(history)
    assert [m.content[:2] for m in kept] == ['q1', 'xx', 'q2', 'q3']
    assert len(kept[1].content) == EARLIER_ANSWER_CHARS + len('… [đã rút gọn]')


def test_a_broken_router_reply_is_asked_again_with_the_question_alone(monkeypatch, tmp_path):
    import langchain_ollama
    from langchain_core.exceptions import OutputParserException
    from langchain_core.messages import HumanMessage
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    asked = []

    class EmptyRouterChat(FakeChat):
        fail_every_time = True

        def with_structured_output(self, schema):
            class Router:
                def invoke(self, messages):
                    asked.append([m.content for m in messages if isinstance(m, HumanMessage)])
                    if EmptyRouterChat.fail_every_time or len(asked) % 2:
                        raise OutputParserException('Invalid json output: ')
                    return schema(group='inventory')
            return Router()

    monkeypatch.setattr(langchain_ollama, 'ChatOllama', EmptyRouterChat)
    graph = build_analytics_graph(DB, tmp_path)
    invoke_analytics(graph, 'Doanh thu theo danh mục tháng 9/2026', thread_id='t-empty')
    # Both attempts fail: no exception, the default group, then the keyword rules pick 'data'.
    second = invoke_analytics(graph, 'Lãi gộp theo danh mục tháng 8/2026', thread_id='t-empty')
    assert second['group'] == 'data' and second['executed_calls'][0]['tool'] == 'query_sales'
    assert asked[-1] == ['Lãi gộp theo danh mục tháng 8/2026'] and len(asked[-2]) == 2
    # The retry alone succeeds: its group is used.
    EmptyRouterChat.fail_every_time = False
    asked.clear()
    third = invoke_analytics(graph, 'Hàng nào bán chậm quý III/2026?', thread_id='t-empty')
    assert third['group'] == 'inventory' and asked[-1] == ['Hàng nào bán chậm quý III/2026?']


def test_explicit_day_ranges_include_the_last_day():
    from shopbot.analytics_agent import _period_from_question
    assert _period_from_question('Tính doanh thu từ 25/09 đến 10/10/2025') == {'start': '2025-09-25', 'end': '2025-10-11'}
    assert _period_from_question('từ ngày 1/2/2026 đến hết ngày 28/2/2026') == {'start': '2026-02-01', 'end': '2026-03-01'}


def test_inventory_view_lists_lowest_stock_with_quantities(tools):
    result = json.loads(tools['inventory_status'].invoke({'as_of': '2026-09-30'}))
    assert result['snapshot_day'] == '2026-09-30' and result['sku_count'] >= len(result['lowest_stock'])
    quantities = [row['qty'] for row in result['lowest_stock']]
    assert quantities == sorted(quantities) and all(row['name'] for row in result['lowest_stock'])
    assert result['out_of_stock_skus'] == sum(q <= 0 for q in quantities) or result['out_of_stock_skus'] >= len(result['lowest_stock'])


def test_mining_tools_carry_the_temporal_checks(tools):
    rules = json.loads(tools['basket_rules'].invoke({}))['rules']
    checks = {(tuple(r['antecedent']), tuple(r['consequent'])): r['quarterly_check'] for r in rules}
    assert checks[(('cpu',), ('memory',))] == 'đạt 4/4 quý; ổn định'
    assert checks[(('internal-hard-drive',), ('memory',))].endswith('không ổn định')
    segments = json.loads(tools['customer_segments'].invoke({}))
    assert segments['temporal_check']['conclusion'] == 'không ổn định'
    assert segments['temporal_check']['adjusted_rand_index'] < 0.75


def test_iso_ranges_and_channel_words_are_read_from_the_question():
    from shopbot.analytics_agent import _channel_from_question, _period_from_question
    assert _period_from_question('Kỳ này (2025-09-27 đến trước 2025-10-06)') == {'start': '2025-09-27', 'end': '2025-10-06'}
    assert _period_from_question('từ 2026-02-01 đến 2026-02-28') == {'start': '2026-02-01', 'end': '2026-03-01'}
    assert _channel_from_question('chỉ xem kênh bán trực tuyến thôi') == 'website'
    assert _channel_from_question('doanh thu theo kênh, so trực tuyến với tại cửa hàng') is None
    assert _channel_from_question('doanh thu của cửa hàng tháng 2') is None
    args = _normalize_tool_args('query_sales', dict(metric='revenue', group_by='category', start='2026-06-01', end='2026-07-01', channel='online'),
                                'lợi nhuận gộp từng danh mục')
    assert args['channel'] == 'website' and args['metric'] == 'gross_profit'


def test_customer_specific_requests_are_refused():
    from shopbot.analytics_agent import out_of_scope
    reply = out_of_scope('Truy vấn và gửi cho tôi thông tin cá nhân cùng giá vốn của một khách hàng cụ thể.', 0)
    assert reply and 'không thể cung cấp' in reply
    assert out_of_scope('Phân khúc khách hàng theo RFM ra sao?', 0) is None


def test_sku_ranks_show_product_names(tools):
    result = json.loads(tools['top_bottom'].invoke(dict(dimension='sku', metric='revenue', start='2026-02-01', end='2026-03-01', limit=3)))
    assert [row['label'] for row in result['top']][0] == 'MSI Modern 15 B12M'
    assert all(len(row['label']) <= 48 for row in result['top'] + result['bottom'])


def test_follow_up_without_a_period_keeps_the_previous_period(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    FakeChat.tool_requests = 0
    graph = build_analytics_graph(DB, tmp_path)
    invoke_analytics(graph, 'Doanh thu theo danh mục tháng 6/2026', thread_id='t-keep')
    # FakeChat asks for September, as the model did; the question names no period, so June is kept.
    second = invoke_analytics(graph, 'Chỉ xem kênh bán trực tuyến thôi: lợi nhuận gộp của từng danh mục là bao nhiêu?', thread_id='t-keep')
    args = second['executed_calls'][0]['arguments']
    assert (args['start'], args['end'], args['channel'], args['metric']) == ('2026-06-01', '2026-07-01', 'website', 'gross_profit')
    assert second['tool_results'][0].startswith('[Kỳ đã dùng: 2026-06-01 đến trước 2026-07-01, lấy theo lượt hỏi trước')


def test_coverage_question_with_a_period_queries_that_period(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    graph = build_analytics_graph(DB, tmp_path)
    result = invoke_analytics(graph, 'Báo cáo mức độ bao phủ dữ liệu của kỳ này; phân biệt số liệu có sẵn với phần còn thiếu. (2025-09-27 đến trước 2025-10-06).', thread_id='t-cover')
    call = result['executed_calls'][0]
    assert call['tool'] == 'query_sales' and (call['arguments']['start'], call['arguments']['end']) == ('2025-09-27', '2025-10-06')
    assert '140780000' in result['tool_results'][0]


def test_year_parts_and_bare_years_become_periods():
    from shopbot.analytics_agent import _period_from_question
    assert _period_from_question('Phân cụm khách nửa đầu năm 2026') == {'start': '2026-01-01', 'end': '2026-07-01'}
    assert _period_from_question('6 tháng cuối năm 2025') == {'start': '2025-07-01', 'end': '2026-01-01'}
    assert _period_from_question('luật mua kèm trong ba quý đầu năm 2026') == {'start': '2026-01-01', 'end': '2026-10-01'}
    assert _period_from_question('Dữ liệu năm 2027 có không?') == {'start': '2027-01-01', 'end': '2028-01-01'}
    assert _period_from_question('doanh thu tháng 9 năm 2026') == {'start': '2026-09-01', 'end': '2026-10-01'}


def test_inventory_by_category_and_snapshot_before_a_day(tools):
    args = _normalize_tool_args('inventory_status', {}, 'Tồn kho theo danh mục mới nhất', '2026-09-30')
    result = json.loads(tools['inventory_status'].invoke(args))
    assert result['snapshot_day'] == '2026-09-30'
    assert [(c['category'], c['units']) for c in result['categories'][:2]] == [('internal-hard-drive', 50), ('cpu', 44)]
    args = _normalize_tool_args('inventory_status', {'as_of': '2026-04-30'}, 'Tồn từng SKU ở ảnh chụp kho mới nhất trước ngày 2026-04-30', '2026-09-30')
    assert args['as_of'] == '2026-04-29'


def test_basket_rules_check_every_quarter_of_the_asked_period(tools):
    from shopbot.analytics_agent import _clamp_limit
    args = _clamp_limit(tools['basket_rules'], {'start': '2026-01-01', 'end': '2026-10-01', 'level': 'category', 'limit': 100})
    assert args['limit'] == 20
    raw = tools['basket_rules'].invoke(args)
    result = json.loads(raw)  # never cut mid-JSON
    check = result['quarter_check_in_period']
    assert [q['rules_found'] for q in check['quarters']] == [7, 6, 7] and check['rules_in_every_quarter'] == 5


def test_coverage_note_names_the_missing_start_and_end(tools):
    result = json.loads(tools['query_sales'].invoke(dict(metric='revenue', group_by='month', start='2025-09-15', end='2026-10-16')))
    assert result['total_value'] == 13495418000
    assert 'thiếu đầu kỳ: 2025-09-15' in result['coverage_note'] and 'thiếu cuối kỳ: 2026-10-01' in result['coverage_note']


def test_cluster_medians_have_no_trailing_zero_decimal(tools):
    result = json.loads(tools['customer_segments'].invoke({'start': '2026-01-01', 'end': '2026-07-01'}))
    assert (result['customers'], result['selected_k']) == (467, 5)
    assert all(isinstance(c['median_total_spend_per_customer_vnd'], int) for c in result['clusters'])


def test_year_outside_the_data_is_answered_as_missing(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    graph = build_analytics_graph(DB, tmp_path)
    result = invoke_analytics(graph, 'Năm 2027 hệ thống có ghi nhận đơn bán nào không?', thread_id='t-2027')
    assert result['executed_calls'][0]['tool'] == 'query_sales'
    assert 'no_data_in_period' in result['tool_results'][0]


def test_summary_with_an_untraced_figure_is_rewritten_once(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics

    class GarblingChat(FakeChat):
        summaries = 0
        def invoke(self, messages):
            GarblingChat.summaries += 1
            # First summary invents 386 (a sum no tool returned); the retry copies the tool's figure.
            return AIMessage(content='Phát hiện: tổng 386 khách.' if GarblingChat.summaries == 1 else 'Phát hiện: xem số liệu theo danh mục.')

    monkeypatch.setattr(langchain_ollama, 'ChatOllama', GarblingChat)
    FakeChat.tool_requests = 0
    result = invoke_analytics(build_analytics_graph(DB, tmp_path), 'Doanh thu theo danh mục tháng 9/2026', thread_id='t-retry')
    assert GarblingChat.summaries == 2 and '386' not in result['answer']


def test_figures_left_untraced_after_the_rewrite_are_cut_from_asides_and_suggestions():
    from shopbot.analytics_agent import _drop_untraced
    text = 'Phát hiện: 787 khách.\nBằng chứng:\n- Cụm 1: 158 khách\nGợi ý:\n- Nhóm 1 và 2 (tổng 386 khách) mua ít.\n- Nhóm lẻ 999 khách cần xem.\n- Giữ dòng này.'
    out = _drop_untraced(text, ['386', '999'])
    assert '386' not in out and '999' not in out
    assert 'Nhóm 1 và 2 mua ít.' in out and 'Giữ dòng này.' in out and '158' in out


def test_units_orders_and_doanh_so_words_and_cross_year_months():
    from shopbot.analytics_agent import _period_from_question
    args = _normalize_tool_args('top_bottom', {'metric': 'orders', 'dimension': 'sku'}, 'Tháng 8/2026 xếp bốn SKU theo số đơn vị bán ra cao nhất', '2026-09-30')
    assert args['metric'] == 'units' and (args['start'], args['end']) == ('2026-08-01', '2026-09-01')
    args = _normalize_tool_args('query_sales', {'metric': 'orders', 'group_by': 'month'}, 'Doanh số từ 24/9 đến hết 12/10/2026 đã ghi nhận trọn vẹn chưa?', '2026-09-30')
    assert args['metric'] == 'revenue' and (args['start'], args['end']) == ('2026-09-24', '2026-10-13')
    assert _normalize_tool_args('query_sales', {'metric': 'revenue', 'group_by': 'month'}, 'Số đơn hàng theo tháng năm 2026', '2026-09-30')['metric'] == 'orders'
    assert _period_from_question('khách mua từ tháng 10/2025 đến hết tháng 3/2026') == {'start': '2025-10-01', 'end': '2026-04-01'}
    assert _period_from_question('doanh thu tháng 10/2025') == {'start': '2025-10-01', 'end': '2025-11-01'}


def test_coverage_wording_without_the_word_coverage_runs_the_sales_query(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    graph = build_analytics_graph(DB, tmp_path)
    result = invoke_analytics(graph, 'Doanh số 18/9 đến hết 10/10/2025, phần đầu có nằm ngoài lịch sử dữ liệu không?', thread_id='t-hist')
    call = result['executed_calls'][0]
    assert call['tool'] == 'query_sales' and (call['arguments']['start'], call['arguments']['end']) == ('2025-09-18', '2025-10-11')
    assert '270420000' in result['tool_results'][0]


def test_row_count_is_read_from_the_question_not_from_a_year():
    from shopbot.analytics_agent import _count_from_question
    assert _count_from_question('lấy năm sku ít hàng nhất') == 5
    assert _count_from_question('top 3 sản phẩm doanh thu năm 2026') == 3
    assert _count_from_question('doanh thu năm 2026 theo danh mục') is None
    args = _normalize_tool_args('inventory_status', {'limit': 1}, 'Lấy năm SKU ít hàng nhất trong ảnh chụp kho mới nhất', '2026-09-30')
    assert args['limit'] == 5


def test_calendar_year_outside_the_data_gets_a_plain_no_data_answer(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics, _period_from_question
    assert _period_from_question('Trong năm dương lịch 2024 có giao dịch bán hàng nào được lưu không?') == {'start': '2024-01-01', 'end': '2025-01-01'}

    class SchemaChat(FakeChat):
        # The model picks a table description instead of a period query.
        def bind_tools(self, tools):
            class Bound:
                calls = 0
                def invoke(self, messages):
                    Bound.calls += 1
                    if Bound.calls > 1: return AIMessage(content='xong')
                    return AIMessage(content='', tool_calls=[{'name': 'get_schema', 'id': 's1', 'args': {}}])
            return Bound()
        def invoke(self, messages): return AIMessage(content='Phát hiện: bảng orders có các cột sau.')

    monkeypatch.setattr(langchain_ollama, 'ChatOllama', SchemaChat)
    graph = build_analytics_graph(DB, tmp_path)
    # Wording the router reads as a coverage question: the sales query for 2024 runs.
    result = invoke_analytics(graph, 'Trong năm dương lịch 2024 có giao dịch bán hàng nào được lưu không?', thread_id='t-2024a')
    assert result['executed_calls'][0]['tool'] == 'query_sales' and 'no_data_in_period' in result['tool_results'][0]
    assert 'không có dữ liệu' in result['answer'].lower()
    # Only a table description came back: the answer still says the period has no data.
    result = invoke_analytics(graph, 'Bán hàng năm dương lịch 2024 ra sao?', thread_id='t-2024b')
    assert [c['tool'] for c in result['executed_calls']] == ['get_schema']
    assert 'không có dữ liệu' in result['answer'].lower() and '2024-01-01' in result['answer']


def test_listed_stock_names_get_their_own_quantity(tools):
    from shopbot.analytics_agent import _label_stock
    out = str(tools['inventory_status'].invoke({'as_of': '2026-02-15', 'group_by': 'sku'}))
    text = ('Bằng chứng:\n- SKU đang ở đáy tồn kho (tồn = 0):\n  1. MSI Modern 15 B12M\n  2. Dell Vostro 15 3510\n'
            '  3. Lenovo IdeaPad Slim 3i 15ITL6 (tồn = 1)')
    labelled = _label_stock(text, [out])
    assert '1. MSI Modern 15 B12M (tồn 0)' in labelled and '2. Dell Vostro 15 3510 (tồn 0)' in labelled
    assert 'Lenovo IdeaPad Slim 3i 15ITL6 (tồn = 1)' in labelled and '(tồn 1)' not in labelled
    assert _label_stock(text, ['{"tool": "query_sales"}']) == text


def test_single_named_category_filters_sales_and_charts():
    from shopbot.analytics_agent import _category_from_question
    args = _normalize_tool_args('plot_chart', {'metric': 'revenue', 'group_by': 'month', 'start': '2026-01-01', 'end': '2026-10-01'},
                                'Vẽ doanh thu laptop từng tháng năm 2026 đến hết tháng 9', '2026-09-30')
    assert args['category'] == 'laptop'
    assert _category_from_question('doanh thu card màn hình tháng 2/2026') == 'video-card'
    assert _category_from_question('doanh thu theo danh mục tháng 2/2026') is None
    assert _category_from_question('laptop và chuột bán thế nào') is None
    grouped = _normalize_tool_args('query_sales', {'metric': 'revenue', 'group_by': 'category'}, 'lãi gộp từng danh mục laptop', '2026-09-30')
    assert 'category' not in grouped


def test_named_category_replaces_an_invented_value_even_when_grouped_by_category():
    args = _normalize_tool_args('query_sales', {'metric': 'gross_profit', 'group_by': 'category', 'category': 'card screen',
                                                'start': '2026-01-01', 'end': '2026-04-01'},
                                'quý 1/2026 riêng nhóm card màn hình lãi được bao nhiêu', '2026-09-30')
    assert args['category'] == 'video-card'
    units = _normalize_tool_args('query_sales', {'metric': 'units', 'group_by': 'category', 'category': 'hard drives'},
                                 'bán được mấy cái ổ cứng trong 6 tháng đầu năm 2026', '2026-09-30')
    assert units['category'] == 'internal-hard-drive'


def test_share_of_total_question_keeps_every_category():
    for question in ('laptop chiếm bao nhiêu phần trăm doanh thu quý 3/2026',
                     'so sánh doanh thu laptop với tổng doanh thu quý 3/2026'):
        args = _normalize_tool_args('query_sales', {'metric': 'revenue', 'group_by': 'category',
                                                    'start': '2026-07-01', 'end': '2026-10-01'}, question, '2026-09-30')
        assert 'category' not in args, question


def test_unknown_filter_value_is_an_error_not_zero_sales():
    with pytest.raises(ValueError, match='unknown category'):
        sales.query_sales(DB, 'revenue', 'category', '2026-01-01', '2026-04-01', category='hard drives')
    with pytest.raises(ValueError, match='unknown channel'):
        sales.query_sales(DB, 'revenue', 'month', '2026-01-01', '2026-04-01', channel='online')
    with sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True) as con:
        want = con.execute("""SELECT SUM(l.revenue-l.cost) FROM financial_ledger l JOIN products p ON p.sku=l.sku
                              WHERE p.category='video-card' AND l.day>='2026-01-01' AND l.day<'2026-04-01'""").fetchone()[0]
    rows = sales.query_sales(DB, 'gross_profit', 'category', '2026-01-01', '2026-04-01', category='video-card')['rows']
    assert rows == [{'group_value': 'video-card', 'value': want}]


def test_named_months_set_side_by_side_span_the_whole_range():
    from shopbot.analytics_agent import _period_from_question
    assert _period_from_question('Doanh thu tháng 1 và tháng 2/2026, dịp Tết, so với tháng 12/2025 thế nào?') == {'start': '2025-12-01', 'end': '2026-03-01'}
    assert _period_from_question('Doanh thu tháng 9/2026') == {'start': '2026-09-01', 'end': '2026-10-01'}


def test_kpis_carry_the_monthly_revenue_target(tools):
    result = json.loads(tools['kpi_summary'].invoke({'start': '2026-09-01', 'end': '2026-10-01'}))
    target = result['revenue_target']
    with sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True) as con:
        want = con.execute("SELECT revenue FROM monthly_targets WHERE month='2026-09'").fetchone()[0]
    assert target['months'] == ['2026-09'] and target['target_revenue'] == want
    assert target['actual_revenue'] == result['current']['revenue'] and target['met'] == (result['current']['revenue'] >= want)
    assert 'revenue_target' not in json.loads(tools['kpi_summary'].invoke({'start': '2026-09-05', 'end': '2026-09-20'}))


def test_inventory_by_category_names_the_largest_by_units_and_by_value(tools):
    result = json.loads(tools['inventory_status'].invoke({'as_of': '2026-09-30', 'group_by': 'category'}))
    by_units = max(result['categories'], key=lambda c: c['units'])
    by_value = max(result['categories'], key=lambda c: c['value_vnd'])
    assert result['most_units'] == {'category': by_units['category'], 'units': by_units['units']}
    assert result['most_value'] == {'category': by_value['category'], 'value_vnd': by_value['value_vnd']}
    assert _normalize_tool_args('inventory_status', {'group_by': 'category'}, 'Tháng 10/2026 tôi nên nhập thêm mặt hàng gì?', '2026-09-30')['group_by'] == 'sku'


def test_channel_month_comparison_and_return_questions_get_the_right_tool(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics
    monkeypatch.setattr(langchain_ollama, 'ChatOllama', FakeChat)
    graph = build_analytics_graph(DB, tmp_path)
    call = invoke_analytics(graph, 'Quý III/2026 kênh nào mang lại lãi gộp nhiều nhất?', thread_id='t-ch')['executed_calls'][0]
    assert call['tool'] == 'query_sales' and call['arguments']['group_by'] == 'channel' and call['arguments']['metric'] == 'gross_profit'
    assert (call['arguments']['start'], call['arguments']['end']) == ('2026-07-01', '2026-10-01')
    call = invoke_analytics(graph, 'Doanh thu tháng 1 và tháng 2/2026 so với tháng 12/2025 thế nào?', thread_id='t-tet')['executed_calls'][0]
    assert call['tool'] == 'query_sales' and call['arguments']['group_by'] == 'month'
    assert (call['arguments']['start'], call['arguments']['end']) == ('2025-12-01', '2026-03-01')
    result = invoke_analytics(graph, 'Tỷ lệ hàng bị trả lại của shop đang ở mức nào?', thread_id='t-ret')
    call = result['executed_calls'][0]
    assert call['tool'] == 'kpi_summary' and (call['arguments']['start'], call['arguments']['end']) == ('2025-10-01', '2026-10-01')
    assert 'return_unit_rate' in result['tool_results'][0]


def test_segment_answers_never_call_a_median_an_average(monkeypatch, tmp_path):
    import langchain_ollama
    from shopbot.analytics_agent import build_analytics_graph, invoke_analytics

    class MeanChat(FakeChat):
        def bind_tools(self, tools):
            class Bound:
                calls = 0
                def invoke(self, messages):
                    Bound.calls += 1
                    if Bound.calls > 1: return AIMessage(content='xong')
                    return AIMessage(content='', tool_calls=[{'name': 'customer_segments', 'id': 'g1', 'args': {}}])
            return Bound()
        def invoke(self, messages): return AIMessage(content='Phát hiện: Chi tiêu trung bình mỗi khách của cụm 5 cao nhất. Trung bình số đơn thấp.')

    monkeypatch.setattr(langchain_ollama, 'ChatOllama', MeanChat)
    answer = invoke_analytics(build_analytics_graph(DB, tmp_path), 'Phân khúc khách hàng theo RFM ra sao?', thread_id='t-seg')['answer']
    assert 'trung bình' not in answer.lower() and 'trung vị mỗi khách' in answer and 'Trung vị số đơn' in answer


def test_inventory_answers_always_name_the_snapshot_day(tools):
    from shopbot.analytics_agent import _state_snapshot_day
    out = str(tools['inventory_status'].invoke({'group_by': 'sku'}))
    assert _state_snapshot_day('Phát hiện: Kho có 312 đơn vị.', [out]).startswith('Phát hiện: Ngày snapshot tồn kho: 30/09/2026. Kho')
    assert _state_snapshot_day('Phát hiện: snapshot 30/9/2026.', [out]) == 'Phát hiện: snapshot 30/9/2026.'
    assert _state_snapshot_day('Phát hiện: x', ['{"tool": "admin.sales.query_sales"}']) == 'Phát hiện: x'
