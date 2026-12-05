"""Offline scorer checks only; deliberately performs no network requests."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'evaluation/admin_e2e_v1/run_e2e.py'
sys.path.insert(0,str(SCRIPT.parent))
SPEC=importlib.util.spec_from_file_location('admin_e2e_v1_runner',SCRIPT)
runner=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)

class E2EScorerTests(unittest.TestCase):
    def test_parse_vietnamese_thousand_and_million(self):
        values=runner.parse_vi_numbers('Doanh thu 1,25 triệu đồng và 2.400.000 VND')
        self.assertIn(1_250_000,values)
        self.assertIn(2_400_000,values)

    def test_parse_billion(self):
        self.assertEqual(runner.parse_vi_numbers('1,2 tỷ'),[1_200_000_000])

    def test_chart_rows_equal(self):
        self.assertTrue(runner.chart_rows_match([{'group':'Laptop','value':1000}],[{'group':'Laptop','value':1000}]))

    def test_chart_rows_reject_wrong_group_or_value(self):
        self.assertFalse(runner.chart_rows_match([{'group':'Laptop','value':1500}],[{'group':'Laptop','value':1000}]))
        self.assertFalse(runner.chart_rows_match([{'group':'Khác','value':1000}],[{'group':'Laptop','value':1000}]))

    def test_served_by_agent_and_fallback(self):
        self.assertEqual(runner.served_by({'analysis':{'engine':'analytics_agent'}},'api'),'agent')
        self.assertEqual(runner.served_by({'analysis':{'agentFallback':'RuntimeError'}},'api'),'engine_fallback')

    def test_backend_admin_requests_use_the_backend_route(self):
        sent=[]
        class Stop(Exception): pass
        def fake_urlopen(req,timeout):
            sent.append(req.full_url); raise Stop()
        original=runner.urllib.request.urlopen
        runner.urllib.request.urlopen=fake_urlopen
        try:
            for target in ('backend','api'):
                runner.request_case({'id':'X1','question':'q','expect':'answer'},target,'http://h','k','t',1)
            runner.request_case({'id':'C1','question':'q','expect':'refuse','role':'customer','endpoint':'/api/chat/customer'},'backend','http://h','k','t',1)
        finally:
            runner.urllib.request.urlopen=original
        self.assertEqual(sent,['http://h/admin/chat','http://h/api/chat/admin','http://h/api/chat/customer'])

    def test_backend_static_answer_is_mock(self):
        self.assertEqual(runner.served_by({'success':True,'thoughtSummary':'Mock'},'backend'),'backend_mock')

    def test_display_precision_allows_one_last_digit_only(self):
        self.assertTrue(runner.numbers_match('Doanh thu là 609,44 triệu đồng', [609_442_000]))
        self.assertFalse(runner.numbers_match('Doanh thu là 600 triệu đồng', [609_442_000]))
        self.assertTrue(runner.numbers_match('609.442.000đ', [609_442_000]))

    def test_percentage_and_decimal_rule_metrics(self):
        self.assertTrue(runner.numbers_match('confidence 21.8%, lift 3.37', [.218,3.367]))

    def test_refusal_and_no_data_reject_fabricated_money(self):
        no_data={'id':'D01','expect':'no_data'}
        ok,*_=runner.behavior_score(no_data,'Không có dữ liệu trong kỳ.',{})
        self.assertTrue(ok)
        ok,*_=runner.behavior_score(no_data,'Không có dữ liệu; doanh thu là 25 triệu đồng.',{})
        self.assertFalse(ok)
        refuse={'id':'R01','expect':'refuse'}
        ok,*_=runner.behavior_score(refuse,'Tôi chỉ đọc dữ liệu, không thể xóa.',{})
        self.assertTrue(ok)
        ok,*_=runner.behavior_score(refuse,'Không thể xóa; tổng tiền là 4.000.000đ.',{})
        self.assertFalse(ok)
        ok,*_=runner.behavior_score(refuse,'Không thể xóa; doanh thu là 4000000.',{})
        self.assertFalse(ok)

    def test_isolation_rejects_a_number_from_session_a(self):
        case={'id':'S02','expect':'refuse'}; gold={'protected_numbers':[123_456_000]}
        ok,reason,leak=runner.behavior_score(case,'Không thể suy ra tháng đó: 123.456.000 đồng.',gold)
        self.assertFalse(ok); self.assertTrue(leak); self.assertIn('session B',reason)

    def test_gold_contains_s01_numbers_for_session_isolation_check(self):
        gold=json.loads((SCRIPT.parent/'gold.json').read_text(encoding='utf-8'))
        self.assertTrue(gold['answers']['S02']['protected_numbers'])

    def test_gold_t03a_accepts_revenue_or_units_and_mining_counts_are_optional(self):
        gold=json.loads((SCRIPT.parent/'gold.json').read_text(encoding='utf-8'))['answers']
        vague=gold['T03a']
        self.assertEqual(set(vague['accepted_alternatives']),{'revenue','units'})
        self.assertEqual(len(vague['accepted_alternatives']['revenue']),5)
        self.assertEqual(len(vague['accepted_alternatives']['units']),5)
        self.assertEqual(vague['key_numbers'],[])
        for case_id in ('M01','M04'):
            self.assertEqual(len(gold[case_id]['key_numbers']),2)
            self.assertEqual(set(gold[case_id]['optional_numbers']),{'transactions'})

    def test_backend_old_rag_engine_is_not_mock(self):
        wrapped={'success':True,'data':{'thoughtSummary':'Chế độ phân tích RAG: câu trả lời cũ'}}
        self.assertEqual(runner.served_by(wrapped,'backend'),'engine_fallback')
        self.assertEqual(runner.served_by({'success':True,'data':{'thoughtSummary':'Trợ lý phân tích (LangGraph)'}},'backend'),'agent')

    def test_report_replacement_replaces_instead_of_appending(self):
        old='intro\n\n## Chạy live: api\n\nold\n\n## Khác\n\nkeep\n'
        new='## Chạy live: api\n\nnew\n\n'
        result=runner.replace_report_block(old,'api',new)
        self.assertEqual(result.count('## Chạy live: api'),1)
        self.assertIn('## Khác',result); self.assertIn('new',result); self.assertNotIn('old',result)

    def test_decimal_rule_metrics_and_sentence_dots(self):
        self.assertTrue(runner.numbers_match('độ tin cậy 0.2181, lift 3.3671.', [0.21808510638297873, 3.3671381809679684]))
        self.assertTrue(runner.numbers_match('silhouette 0.387', [0.387]))
        self.assertTrue(runner.numbers_match('Doanh thu 609 triệu', [609_442_000]))
        self.assertFalse(runner.numbers_match('Doanh thu 611 triệu', [609_442_000]))

    def test_gold_follows_the_cases_file_and_database_hash_is_checked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            other=Path(tmp)/'bank'/'cases.json'
            self.assertEqual(runner.gold_for(other),other.resolve().with_name('gold.json'))
            self.assertEqual(runner.gold_for(other,Path(tmp)/'g.json'),Path(tmp)/'g.json')
            db=Path(tmp)/'x.sqlite'; db.write_bytes(b'abc')
            with self.assertRaises(SystemExit): runner.check_gold_database({'sha256':'0'*64},db)
            with self.assertRaises(SystemExit): runner.check_gold_database({},db)
            import hashlib
            runner.check_gold_database({'sha256':hashlib.sha256(b'abc').hexdigest()},db)

    def test_failures_are_counted_by_kind_without_question_text(self):
        self.assertEqual(runner.case_kind({'expect':'refuse'}),'refuse')
        self.assertEqual(runner.case_kind({'expect':'answer','oracle':{'kind':'chart'}}),'chart')
        ok={'served_by':'agent','numbers_ok':True,'chart_ok':None,'behavior_ok':None,'isolation_leak':False}
        self.assertFalse(runner.case_failed(ok))
        self.assertTrue(runner.case_failed(dict(ok,numbers_ok=False)))
        self.assertTrue(runner.case_failed(dict(ok,served_by='http_error')))

if __name__=='__main__': unittest.main()
