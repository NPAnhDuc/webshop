import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
builder=load('advisor11_builder',ROOT/'scripts/build_advisor_sft_v11.py')
scorer=load('advisor11_eval',ROOT/'training/kaggle_upload/advisor_v11_ds/advisor_eval_v11.py')
job=load('advisor11_job',ROOT/'scripts/kaggle_advisor_job_v11.py')


def rows(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def test_gold_and_grouped_splits_are_valid():
    examples=builder.build();assert builder.validate(examples)
    assert len(examples)==711
    for row in examples:assert scorer.assess(row,json.loads(row['messages'][2]['content']))['passed'],row.get('family')


@pytest.mark.parametrize('index',[28,35,53,73,76])
def test_five_previously_false_fails_accept_equivalent_supported_answers(index):
    dev=rows(ROOT/'training/kaggle_upload/advisor_v10_ds/dev.jsonl')
    predictions=json.loads((ROOT.parent/'outputs/ai-advisor-training-20261119/result/tuned-full-development-responses.json').read_text(encoding='utf-8'))
    assert scorer.assess(dev[index],predictions[index]['prediction'])['passed']


@pytest.mark.parametrize('index',[33,44,65,67,84,85])
def test_real_capability_alignment_and_vague_question_errors_still_fail(index):
    dev=rows(ROOT/'training/kaggle_upload/advisor_v10_ds/dev.jsonl')
    predictions=json.loads((ROOT.parent/'outputs/ai-advisor-training-20261119/result/tuned-full-development-responses.json').read_text(encoding='utf-8'))
    assert not scorer.assess(dev[index],predictions[index]['prediction'])['passed']


def test_invented_number_and_omitted_policy_conditions_are_rejected():
    example=next(r for r in builder.build() if r.get('family')=='ram')
    pred=json.loads(example['messages'][2]['content']);pred['claims'][0]['text']='Máy có 999GB RAM.'
    assert not scorer.assess(example,pred)['passed']
    example=next(r for r in builder.build() if r.get('family')=='policy_conditions')
    pred=json.loads(example['messages'][2]['content']);pred['claims'][0]['text']='Bạn được đổi trong 7 ngày.'
    assert not scorer.assess(example,pred)['passed']


def test_equivalent_money_and_decimal_formats():
    assert scorer.quantities('14.500.000đ')==scorer.quantities('14,5 triệu')
    assert scorer.quantities('1.35kg')==scorer.quantities('1,35 kg')


def test_natural_benchmark_stays_out_of_train_and_validation():
    packed=ROOT/'training/kaggle_upload/advisor_v11_ds'
    training=rows(packed/'train.jsonl')+rows(packed/'dev.jsonl');natural=rows(packed/'natural-eval.jsonl')
    assert len(natural)==30 and len({r['case_id'] for r in natural})==30
    known={r['messages'][1]['content'] for r in training}
    assert all(r['messages'][1]['content'] not in known for r in natural)
    assert sum(bool(json.loads(r['messages'][1]['content']).get('history')) for r in natural)>=15
    for row in natural:assert scorer.assess(row,json.loads(row['messages'][2]['content']))['passed'],row['case_id']
    for split,digest in job.FROZEN.items():
        assert hashlib.sha256((packed/f'{split}.jsonl').read_bytes()).hexdigest()==digest


def test_v10_raw_score_remains_untouched():
    data=json.loads((ROOT.parent/'outputs/ai-advisor-training-20261119/result/comparison.json').read_text(encoding='utf-8'))
    assert data['development']['passed']==79 and data['development']['n']==89
