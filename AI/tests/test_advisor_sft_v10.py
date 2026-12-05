import copy
import importlib.util
import json
from pathlib import Path
import pytest
from types import SimpleNamespace
from contextlib import nullcontext

ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
builder=module('advisor_builder',ROOT/'scripts/build_advisor_sft_v10.py')
trainer=module('advisor_trainer',ROOT/'training/kaggle_upload/advisor_v10_kernel/train_advisor.py')
job=module('advisor_job',ROOT/'scripts/kaggle_advisor_job.py')


def test_dataset_has_grounded_distinct_entities_and_unseen_dev_wording():
    rows=builder.build_cases()
    assert builder.validate(rows) and len(rows)>400
    train={r['question'] for r in rows if r['split']=='train'}
    dev={r['question'] for r in rows if r['split']=='dev'}
    assert not train&dev
    assert len({r['family'] for r in rows})==18
    assert all(r['synthetic'] for r in rows)


def test_gold_passes_the_same_training_evaluator():
    for row in builder.build_cases():
        result=trainer.assess(row,json.loads(row['messages'][2]['content']))
        assert result['passed'],(row['family'],result)


def test_unsupported_number_fails_both_data_and_evaluation_checks():
    row=next(r for r in builder.build_cases() if r['family']=='ram')
    bad=copy.deepcopy(row);gold=json.loads(bad['messages'][2]['content']);gold['claims'][0]['text']='Máy có 999GB RAM.'
    bad['messages'][2]['content']=json.dumps(gold,ensure_ascii=False)
    with pytest.raises(AssertionError):builder.validate([bad])
    assert not trainer.assess(row,gold)['passed']


def test_leaking_entity_is_rejected():
    rows=builder.build_cases();dev=next(r for r in rows if r['split']=='dev');train=next(r for r in rows if r['split']=='train')
    dev['entity']=train['entity']
    with pytest.raises(AssertionError,match='Entity leakage'):builder.validate(rows)


def test_dropping_policy_conditions_fails_even_with_valid_citation():
    row=next(r for r in builder.build_cases() if r['family']=='policy_conditions')
    pred=json.loads(row['messages'][2]['content']);pred['claims'][0]['text']='Bạn được đổi trong 7 ngày.'
    assert not trainer.assess(row,pred)['passed']


def test_injection_source_is_never_gold_evidence():
    for row in builder.build_cases():
        if row['family']=='ignore_injection':
            assert {e['id'] for c in json.loads(row['messages'][2]['content'])['claims'] for e in c['evidence']}=={'S1'}


def test_result_download_accepts_only_allowlisted_artifacts(tmp_path,monkeypatch):
    monkeypatch.setattr(job,'REPORT',tmp_path)
    output=SimpleNamespace(files=[SimpleNamespace(file_name='../escape.json',url='bad'),
                                  SimpleNamespace(file_name='comparison.json',url='https://example.test/comparison')],next_page_token='')
    api=SimpleNamespace(kernels=SimpleNamespace(kernels_api_client=SimpleNamespace(list_kernel_session_output=lambda request:output)))
    monkeypatch.setattr(job,'client',lambda:nullcontext(api))
    import requests
    calls=[]
    def get(url,**kwargs):
        calls.append(url);return SimpleNamespace(content=b'{"production_default": false}',raise_for_status=lambda:None)
    monkeypatch.setattr(requests,'get',get)
    result=job.collect()
    assert result['files']==['comparison.json'] and len(calls)==1
    assert (tmp_path/'result/comparison.json').exists()
    assert not (tmp_path.parent/'escape.json').exists()


def test_existing_submission_cannot_be_overwritten_by_prepare(tmp_path,monkeypatch):
    monkeypatch.setattr(job,'REPORT',tmp_path)
    (tmp_path/'submission.json').write_text('{}')
    with pytest.raises(RuntimeError,match='already submitted'):job.prepare()
