import copy
import importlib.util
import json
from pathlib import Path
import pytest

PATH=Path(__file__).resolve().parents[1]/'scripts/build_advisor_multiturn_v12.py'
spec=importlib.util.spec_from_file_location('multiturn_v12',PATH)
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)


@pytest.fixture(scope='module')
def corpus():
    snapshot=builder.snapshot()
    questions=PATH.parents[2]/'outputs/ai-data-v12-20261120/gemini/reviewed-questions.json'
    variants=json.loads(questions.read_text(encoding='utf-8'))
    return builder.build(snapshot,variants)


def test_whole_families_and_skus_are_separated(corpus):
    conversations,rows,registry=corpus
    report=builder.validate(conversations,rows,registry)
    assert report['split_conversations']==dict(train=192,dev=48)
    assert report['split_turns']==dict(train=576,dev=144)
    assert report['family_disjoint'] and report['sku_disjoint']


def test_fabricated_numeric_answer_is_rejected(corpus):
    conversations,rows,registry=copy.deepcopy(corpus)
    gold=json.loads(rows[0]['messages'][2]['content'])
    gold['claims'][0]['text']='Giá sản phẩm là 987.654.321đ.'
    rows[0]['messages'][2]['content']=json.dumps(gold)
    with pytest.raises(AssertionError):builder.validate(conversations,rows,registry)


def test_fabricated_quote_is_rejected(corpus):
    conversations,rows,registry=copy.deepcopy(corpus)
    gold=json.loads(rows[0]['messages'][2]['content'])
    gold['claims'][0]['evidence'][0]['quote']='Hàng mới được bảo hành trọn đời.'
    rows[0]['messages'][2]['content']=json.dumps(gold)
    with pytest.raises(AssertionError):builder.validate(conversations,rows,registry)


def test_memory_from_another_conversation_is_rejected(corpus):
    conversations,rows,registry=copy.deepcopy(corpus)
    payload=json.loads(rows[1]['messages'][1]['content'])
    payload['history'][0]['content']='Hội thoại không liên quan của người khác'
    rows[1]['messages'][1]['content']=json.dumps(payload)
    with pytest.raises(AssertionError):builder.validate(conversations,rows,registry)


def test_cross_split_catalog_distractor_is_rejected(corpus):
    conversations,rows,registry=copy.deepcopy(corpus)
    train=next(r for r in rows if r['split']=='train')
    devsource=next(s for s in registry.values() if s['id'].startswith('catalog:') and builder.split_sku(s['id'].split(':')[1])=='dev')
    payload=json.loads(train['messages'][1]['content']);payload['sources'].append(devsource)
    train['messages'][1]['content']=json.dumps(payload)
    with pytest.raises(AssertionError):builder.validate(conversations,rows,registry)


def test_exact_price_has_negative_examples(corpus):
    conversations,_,_=corpus
    exact=[c for c in conversations if c['family']=='exact_price_vs_cap']
    assert len(exact)==12 and all(c['split']=='dev' for c in exact)
    assert any('không bằng' in c['turns'][1]['claims'][0]['text'] for c in exact)


def test_policy_sources_and_snapshot_boundary(corpus):
    _,rows,_=corpus
    origins={s['origin'] for r in rows for s in json.loads(r['messages'][1]['content'])['sources']}
    assert all('evaluation/' not in p and '.env' not in p and 'cleaned/' not in p for p in origins)
    assert rows and all(r['source_status']=='repository_demo_not_live_shop' for r in rows)


def test_unknown_budget_is_not_asked_again(corpus):
    conversations,_,_=corpus
    for c in conversations:
        if c['family']=='unknown_budget':
            followup=c['turns'][1]
            assert 'chưa biết' in followup['user']
            assert followup['missing']==['Bạn thường dùng phần mềm nào?']


def test_refund_and_installment_qualifiers_are_retained(corpus):
    conversations,_,_=corpus
    for c in conversations:
        if c['family']=='returns_policy':
            text=c['turns'][2]['claims'][0]['text']
            assert 'chưa kích hoạt' in text and 'nguyên tem' in text and '100%' in text
        if c['family']=='installment_policy':
            assert 'nhãn' in c['turns'][0]['claims'][0]['text']
