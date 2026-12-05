"""Private v11 training runner; benchmark is an immutable evaluation-only file."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('advisor_job_v10_shared',ROOT/'scripts/kaggle_advisor_job.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
shared.REPORT=ROOT.parent/'outputs/ai-advisor-training-20261120-v11'
shared.DATA=ROOT/'training/kaggle_upload/advisor_v11_ds'
shared.KERNEL=ROOT/'training/kaggle_upload/advisor_v11_kernel'
shared.SLUG='shopbot-advisor-v11-train'
shared.DATA_SLUG='shopbot-advisor-sft-v11-20261120'
FROZEN={'train':'41333307c8ee4334dfeb6c538523849a6a3915234c7d81557a0d1ec85bcfa996',
        'dev':'51c65aed60e81bbcc16c715150112a4d72acdf29a849da3e3bc91ae48a71e284'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    if (shared.REPORT/'submission.json').exists():raise RuntimeError('Already submitted; cannot overwrite this candidate')
    sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
    import build_advisor_sft_v11 as builder
    from shopbot.rag_answer import validate_claim
    scorer_path=shared.DATA/'advisor_eval_v11.py'
    s=importlib.util.spec_from_file_location('advisor_eval_v11',scorer_path);scorer=importlib.util.module_from_spec(s);s.loader.exec_module(scorer)
    source=ROOT/'data/finetune_advisor_20261120_v11'
    card=json.loads((source/'DATA_CARD.json').read_text(encoding='utf-8'))
    for split in ('train','dev'):
        assert sha(source/f'{split}.jsonl')==FROZEN[split]==card['sha256'][split],'Frozen train/dev changed after benchmark creation'
        shutil.copy2(source/f'{split}.jsonl',shared.DATA/f'{split}.jsonl')
    raw=json.loads((ROOT/'evaluation/advisor_natural_v11_20261120/reviewed-cases.json').read_text(encoding='utf-8'))
    assert len(raw)==30 and len({r['case_id'] for r in raw})==30
    assert sum(bool(r['payload'].get('history')) for r in raw)>=15
    natural=[]
    selector_system=next(r['messages'][0]['content'] for r in builder.build() if r.get('family')=='period_alignment')
    for row in raw:
        example=dict(case_id=row['case_id'],task=row['task'],family=row['family'],expect=row['expect'],
                     split='natural_eval',origin='v11_independent_benchmark_reviewed_before_inference',synthetic=True,
                     question=row['payload']['question'],messages=[dict(role='system',content=builder.SYSTEM if row['task']=='advisor' else selector_system),
                     dict(role='user',content=json.dumps(row['payload'],ensure_ascii=False)),
                     dict(role='assistant',content=json.dumps(row['expected'],ensure_ascii=False))])
        assert scorer.assess(example,row['expected'])['passed'],row['case_id']
        if row['task']=='advisor':
            lookup={s['id']:s for s in row['payload']['sources']}
            assert all(validate_claim(c,lookup) for c in row['expected']['claims']),row['case_id']
        natural.append(example)
    train_dev=[json.loads(line) for split in ('train','dev') for line in (shared.DATA/f'{split}.jsonl').read_text(encoding='utf-8').splitlines()]
    known_questions={r['question'] for r in train_dev};known_inputs={r['messages'][1]['content'] for r in train_dev}
    assert all(r['question'] not in known_questions and r['messages'][1]['content'] not in known_inputs for r in natural),'Benchmark overlaps train/dev'
    (shared.DATA/'natural-eval.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in natural),encoding='utf-8')
    card.update(natural_eval_sha256=sha(shared.DATA/'natural-eval.jsonl'),evaluator_sha256=sha(scorer_path),natural_eval_n=30,
                benchmark_use='Paired base/tuned inference only, not gradient, validation loss, checkpoint selection or parameter tuning',
                benchmark_authorship='Gemini generated after train freeze; Codex reviewed source consistency/labels before any v11 inference; not a blind human benchmark')
    (shared.DATA/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=2),encoding='utf-8')
    (shared.DATA/'dataset-metadata.json').write_text(json.dumps(dict(title=shared.DATA_SLUG,id=f'{shared.OWNER}/{shared.DATA_SLUG}',licenses=[dict(name='other')]),indent=2),encoding='utf-8')
    metadata=dict(id=f'{shared.OWNER}/{shared.SLUG}',title=shared.SLUG,code_file='train_advisor.py',language='python',kernel_type='script',
                  is_private=True,enable_gpu=True,enable_tpu=False,enable_internet=True,dataset_sources=[f'{shared.OWNER}/{shared.DATA_SLUG}'],
                  kernel_sources=[],competition_sources=[],model_sources=[],machine_shape='NvidiaTeslaT4')
    (shared.KERNEL/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    assert {p.name for p in shared.DATA.iterdir() if p.is_file()}=={'train.jsonl','dev.jsonl','DATA_CARD.json','dataset-metadata.json','natural-eval.jsonl','advisor_eval_v11.py'}
    shared.save('prepared.json',dict(counts=card['counts'],sha256=card['sha256'],natural_eval_n=30,
                                   natural_eval_sha256=card['natural_eval_sha256'],evaluator_sha256=card['evaluator_sha256'],
                                   dataset=f'{shared.OWNER}/{shared.DATA_SLUG}',kernel=f'{shared.OWNER}/{shared.SLUG}',private=True,production_default=False))
    print(json.dumps(dict(prepared=True,counts=card['counts'],natural_eval_n=30)))


def collect():
    # The shared collector intentionally downloads only its allowlist. Add the
    # v11 natural benchmark reports without exposing model blobs or arbitrary paths.
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
    import requests
    result=shared.collect();target=shared.REPORT/'result'
    request=ApiListKernelSessionOutputRequest();request.user_name=shared.OWNER;request.kernel_slug=shared.SLUG;request.page_size=100
    allowed={'natural-base-metrics.json','natural-base-responses.json','natural-tuned-metrics.json','natural-tuned-responses.json'}
    with shared.client() as api:
        for _ in range(30):
            response=api.kernels.kernels_api_client.list_kernel_session_output(request)
            for item in response.files or []:
                if item.file_name not in allowed:continue
                download=requests.get(item.url,timeout=(5,60));download.raise_for_status();value=download.json()
                (target/item.file_name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
                result['files'].append(item.file_name)
            if not response.next_page_token:break
            request.page_token=response.next_page_token
    result['files']=sorted(set(result['files']));shared.save('collected.json',result);return result


def submit():
    # A just-created private dataset can briefly deny its status lookup. Retry
    # only that pre-submission phase; never replay an uncertain GPU submission.
    for attempt in range(5):
        try:return shared.submit()
        except Exception as exc:
            progress=shared.REPORT/'submission-progress.json'
            phase=json.loads(progress.read_text(encoding='utf-8')).get('phase') if progress.exists() else ''
            response=getattr(exc,'response',None)
            safe_retry=(response is not None and response.status_code==403 and phase=='wait_for_dataset_processing'
                        and (shared.REPORT/'dataset-created.json').exists() and not (shared.REPORT/'submission.json').exists())
            if not safe_retry or attempt==4:raise
            print(json.dumps(dict(phase='waiting_for_new_private_dataset',retry_in_seconds=15)),flush=True)
            time.sleep(15)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','submit','status','logs','collect']);args=parser.parse_args()
    try:
        if args.action=='submit':
            prepared=json.loads((shared.REPORT/'prepared.json').read_text(encoding='utf-8'))
            assert {p.name for p in shared.DATA.iterdir() if p.is_file()}=={'train.jsonl','dev.jsonl','DATA_CARD.json','dataset-metadata.json','natural-eval.jsonl','advisor_eval_v11.py'},'Unexpected upload file'
            assert sha(shared.DATA/'natural-eval.jsonl')==prepared['natural_eval_sha256']
            assert sha(shared.DATA/'advisor_eval_v11.py')==prepared['evaluator_sha256']
        {'prepare':prepare,'submit':submit,'status':shared.status,'logs':shared.logs,'collect':collect}[args.action]()
    except Exception as exc:
        error=dict(action=args.action,error_type=type(exc).__name__)
        response=getattr(exc,'response',None)
        if response is not None:error['http_status']=response.status_code
        shared.save('last-error.json',error);print(json.dumps(error));raise SystemExit(1)


if __name__=='__main__':main()
