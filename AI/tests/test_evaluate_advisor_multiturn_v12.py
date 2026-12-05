import importlib.util
import json
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('eval_multiturn',ROOT/'scripts/evaluate_advisor_multiturn_v12.py')
evaluator=importlib.util.module_from_spec(spec);spec.loader.exec_module(evaluator)
ROWS=[json.loads(s) for s in (evaluator.DATA/'dev.jsonl').read_text(encoding='utf-8').splitlines()]


def test_reference_answers_pass_diagnostic():
    failures=[(r['id'],evaluator.grade(r,r['messages'][2]['content'])) for r in ROWS if not evaluator.grade(r,r['messages'][2]['content'])['passed']]
    assert failures==[]


def test_bad_schema_does_not_pass():
    assert evaluator.grade(ROWS[0],'{}')['reasons']==['invalid_json_schema']


def test_price_losing_three_zeros_is_rejected():
    row=ROWS[0];gold=json.loads(row['messages'][2]['content'])
    gold['claims'][0]['text']='Mẫu này giá 19.900đ.'
    reasons=evaluator.grade(row,json.dumps(gold))['reasons']
    assert 'required_money_missing_or_changed' in reasons
    assert 'invalid_quote_or_unsupported_number' in reasons


def test_lost_refund_conditions_is_rejected():
    row=next(r for r in ROWS if r['family']=='returns_policy' and r['id'].endswith('turn3'))
    gold=json.loads(row['messages'][2]['content']);gold['claims'][0]['text']='Trả hàng trong 7 ngày được hoàn 100% giá đã trả.'
    reasons=evaluator.grade(row,json.dumps(gold))['reasons']
    assert 'activation_condition' in reasons and 'seal_condition' in reasons


def test_wrong_exact_price_relation_is_rejected():
    row=next(r for r in ROWS if r['family']=='exact_price_vs_cap' and r['id'].endswith('turn2') and 'không bằng' in r['messages'][2]['content'])
    gold=json.loads(row['messages'][2]['content']);gold['claims'][0]['text']=gold['claims'][0]['text'].replace('không bằng','bằng')
    assert 'exact_price_relation_wrong' in evaluator.grade(row,json.dumps(gold))['reasons']


def test_invented_quote_is_rejected():
    row=ROWS[0];gold=json.loads(row['messages'][2]['content']);gold['claims'][0]['evidence'][0]['quote']='Giá đặc biệt áp dụng cho khách VIP.'
    assert 'invalid_quote_or_unsupported_number' in evaluator.grade(row,json.dumps(gold))['reasons']
