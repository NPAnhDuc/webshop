"""Prepare and run only the private advisor-v10 job. Credentials stay in env."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parent
REPORT=REPO/'outputs/ai-advisor-training-20261119'
DATA=ROOT/'training/kaggle_upload/advisor_v10_ds'
KERNEL=ROOT/'training/kaggle_upload/advisor_v10_kernel'
OWNER='nguynphananhc'
SLUG='shopbot-advisor-v10-train'
DATA_SLUG='shopbot-advisor-sft-v10-20261119'


def save(name,value):
    REPORT.mkdir(parents=True,exist_ok=True)
    (REPORT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


def prepare():
    if (REPORT/'submission.json').exists():raise RuntimeError('Do not rewrite data for an already submitted candidate')
    DATA.mkdir(parents=True,exist_ok=True)
    source=ROOT/'data/finetune_advisor_20261119_v10'
    card=json.loads((source/'DATA_CARD.json').read_text(encoding='utf-8'))
    counts={};digests={};rng=random.Random(20261119)
    controls={}
    v9=ROOT/'data/finetune_qwen_20261109_v9'
    oldcard=json.loads((v9/'DATA_CARD.json').read_text(encoding='utf-8'))
    for split in ('train','dev'):
        original=(source/f'{split}.jsonl').read_bytes()
        assert hashlib.sha256(original).hexdigest()==card['sha256'][split]
        replay_path=v9/f'{split}.jsonl'
        assert hashlib.sha256(replay_path.read_bytes()).hexdigest()==oldcard['sha256'][split]
        rows=[json.loads(s) for s in original.decode('utf-8').splitlines() if s.strip()]
        previous=[json.loads(s) for s in replay_path.read_text(encoding='utf-8').splitlines() if s.strip()]
        replay=[]
        for task in ('router','selector'):
            # Short controls reduce memory pressure; do not truncate any example.
            candidates=[r for r in previous if r['task']==task and sum(len(m['content']) for m in r['messages'])<8000]
            rng.shuffle(candidates);replay+=candidates[:40 if split=='train' else 10]
        controls[split]=len(replay)
        assert len(replay)==(80 if split=='train' else 20)
        rows+=replay;rng.shuffle(rows)
        path=DATA/f'{split}.jsonl'
        path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
        counts[split]=len(rows);digests[split]=hashlib.sha256(path.read_bytes()).hexdigest()
    card.update(counts=counts,sha256=digests,advisor_counts=card['counts'],v9_replay_counts=controls,
                replay_source='Existing v9 train/dev, hashes checked against its card; no evaluation banks opened')
    (DATA/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=2),encoding='utf-8')
    (DATA/'dataset-metadata.json').write_text(json.dumps(dict(title=DATA_SLUG,id=f'{OWNER}/{DATA_SLUG}',licenses=[dict(name='other')]),indent=2),encoding='utf-8')
    metadata=dict(id=f'{OWNER}/{SLUG}',title=SLUG,code_file='train_advisor.py',language='python',kernel_type='script',
                  is_private=True,enable_gpu=True,enable_tpu=False,enable_internet=True,
                  dataset_sources=[f'{OWNER}/{DATA_SLUG}'],kernel_sources=[],competition_sources=[],model_sources=[],machine_shape='NvidiaTeslaT4')
    (KERNEL/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    allowed={'train.jsonl','dev.jsonl','DATA_CARD.json','dataset-metadata.json'}
    assert {p.name for p in DATA.iterdir()}==allowed
    assert {p.name for p in KERNEL.iterdir() if p.is_file()}=={'train_advisor.py','kernel-metadata.json'}
    save('prepared.json',dict(counts=counts,advisor_counts=card['advisor_counts'],v9_replay_counts=controls,sha256=digests,
                              dataset=f'{OWNER}/{DATA_SLUG}',kernel=f'{OWNER}/{SLUG}',private=True,production_default=False))
    print(json.dumps(dict(prepared=True,counts=counts,private=True)))


def client():
    token=os.environ.get('KAGGLE_API_TOKEN')
    if not token:raise RuntimeError('KAGGLE_API_TOKEN is required in this process environment')
    from kagglesdk import KaggleClient
    return KaggleClient(api_token=token)


def status():
    from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelSessionStatusRequest
    request=ApiGetKernelSessionStatusRequest();request.user_name=OWNER;request.kernel_slug=SLUG
    with client() as api:response=api.kernels.kernels_api_client.get_kernel_session_status(request)
    result=json.loads(str(response));save('status.json',result);print(json.dumps(result),flush=True);return result


def logs():
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
    request=ApiListKernelSessionOutputRequest();request.user_name=OWNER;request.kernel_slug=SLUG
    with client() as api:response=api.kernels.kernels_api_client.list_kernel_session_output(request)
    text=response.log or ''
    text=text.replace(os.environ['KAGGLE_API_TOKEN'],'[redacted]')
    text=re.sub(r'https?://\S+','[URL omitted]',text)
    text=re.sub(r'(?:KGAT_|rnd_)[A-Za-z0-9_\-]+','[redacted]',text)
    lines=text.splitlines()
    if lines:(REPORT/'kernel-snapshot.log').write_text(text,encoding='utf-8')
    important=[line for line in lines if any(s in line for s in ('PHASE','Traceback','Error','loss','baseline','base ','train','CUDA','Unsloth'))]
    print(json.dumps(dict(captured_lines=len(lines),summary=important[-10:]),ensure_ascii=False))


def collect():
    import requests
    from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
    allowed={'comparison.json','training.json','progress.json','data_card.json','environment.json',
             'base-metrics.json','tuned-metrics.json','tuned-full-development-metrics.json',
             'base-responses.json','tuned-responses.json','tuned-full-development-responses.json','export-error.json'}
    target=REPORT/'result';target.mkdir(parents=True,exist_ok=True);downloaded=[]
    request=ApiListKernelSessionOutputRequest();request.user_name=OWNER;request.kernel_slug=SLUG;request.page_size=100
    with client() as api:
        for _ in range(30):
            response=api.kernels.kernels_api_client.list_kernel_session_output(request)
            for item in response.files or []:
                if item.file_name not in allowed:continue
                result=requests.get(item.url,timeout=(5,60));result.raise_for_status()
                text=result.content.decode('utf-8-sig')
                # Never save signed download URLs or credential-bearing diagnostics.
                if re.search(r'(?:KGAT_|rnd_)[A-Za-z0-9_\-]{12,}',text):raise RuntimeError('Credential-like output rejected')
                value=json.loads(text)
                (target/item.file_name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
                downloaded.append(item.file_name)
            if not response.next_page_token:break
            request.page_token=response.next_page_token
    summary=dict(files=sorted(downloaded),complete_comparison='comparison.json' in downloaded,production_default=False)
    save('collected.json',summary);print(json.dumps(summary),flush=True);return summary


def watch():
    # The native launcher supplies credentials in memory; no token file is made.
    import msvcrt
    lock=(REPORT/'watcher.lock').open('a+b');lock.seek(0);lock.write(b'1');lock.flush();lock.seek(0)
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    try:
        deadline=time.monotonic()+3*3600
        while time.monotonic()<deadline:
            try:
                current=status();save('watcher.json',dict(pid=os.getpid(),status=current['status'],checked_at=time.time()))
                if current['status'] in {'COMPLETE','ERROR','CANCELLED','CANCELED'}:
                    logs();files=collect()
                    if current['status']=='COMPLETE' and not files['complete_comparison']:
                        save('watcher.json',dict(pid=os.getpid(),status='waiting_for_outputs',checked_at=time.time()))
                        time.sleep(60);continue
                    with (REPO/'node.txt').open('a',encoding='utf-8') as journal:
                        journal.write(f"\ncodex: theo dõi tự động advisor-v10: Kaggle {current['status']}; metadata/kết quả được thu về outputs/ai-advisor-training-20261119, comparison_present={files['complete_comparison']}. Chưa duyệt chất lượng hay thay model demo.\n")
                    return
            except Exception as exc:
                save('watcher.json',dict(pid=os.getpid(),status='retry_pending',error_type=type(exc).__name__,checked_at=time.time()))
            time.sleep(60)
        save('watcher.json',dict(pid=os.getpid(),status='monitor_deadline_reached',checked_at=time.time()))
    finally:lock.close()


def submit():
    assert os.environ.get('KAGGLE_API_TOKEN'),'Pass credentials only through the process environment'
    # Isolate SDK configuration from the user's credential files.
    empty=ROOT/'runtime/kaggle-advisor-empty-config';empty.mkdir(parents=True,exist_ok=True)
    os.environ['KAGGLE_CONFIG_DIR']=str(empty)
    def audit(event,args):
        if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
            path=str(args[0]).replace('\\','/').lower()
            if ('/evaluation/' in path or '/.kaggle/' in path or '/.config/kaggle/' in path
                    or Path(path).name in {'.env','render-env.local.txt','access_token','application_default_credentials.json'}):
                raise PermissionError('Protected file access denied')
    sys.addaudithook(audit)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate()
    # Upload exactly this allow-listed private bundle, never the repo tree.
    prepared=json.loads((REPORT/'prepared.json').read_text(encoding='utf-8'))
    for split in ('train','dev'):
        assert hashlib.sha256((DATA/f'{split}.jsonl').read_bytes()).hexdigest()==prepared['sha256'][split]
    marker=REPORT/'submission.json'
    if marker.exists():raise RuntimeError('A submission marker already exists; check status rather than starting another GPU run')
    if not (REPORT/'dataset-created.json').exists():
        save('submission-progress.json',dict(phase='upload_private_dataset'))
        created=api.dataset_create_new(str(DATA),public=False,quiet=True,convert_to_csv=False)
        save('dataset-created.json',json.loads(str(created)))
        if getattr(created,'error',None):raise RuntimeError('Dataset upload returned an error')
    ready=False
    save('submission-progress.json',dict(phase='wait_for_dataset_processing'))
    for _ in range(30):
        state=str(api.dataset_status(f'{OWNER}/{DATA_SLUG}')).lower()
        if state=='ready':ready=True;break
        if state in {'error','failed'}:raise RuntimeError('Private dataset processing failed')
        time.sleep(2)
    if not ready:raise RuntimeError('Dataset still processing; do not submit duplicate training jobs')
    save('submission-progress.json',dict(phase='submit_gpu_candidate'))
    submitted=api.kernels_push(str(KERNEL),acc='NvidiaTeslaT4',timeout='7200',no_run=False)
    result=json.loads(str(submitted));result['private']=True;result['production_default']=False
    save('submission.json',result);save('submission-progress.json',dict(phase='accepted',timeout_seconds=7200))
    print(json.dumps(result))


def retry_failed():
    current=status()
    if current['status'] not in {'ERROR','CANCELED','CANCELLED'}:
        raise RuntimeError('Retry is permitted only after the previous GPU session has terminated')
    marker=json.loads((REPORT/'submission.json').read_text(encoding='utf-8'))
    version=int(marker['versionNumber'])
    if version>=2:raise RuntimeError('Do not automatically spend further GPU quota; investigate the repeated failure first')
    archive=REPORT/f'attempt-{version}';archive.mkdir(exist_ok=True)
    for name in ('submission.json','status.json','collected.json','kernel-snapshot.log'):
        path=REPORT/name
        if path.exists():shutil.copy2(path,archive/name)
    if (REPORT/'result').exists():shutil.copytree(REPORT/'result',archive/'result',dirs_exist_ok=True)
    empty=ROOT/'runtime/kaggle-advisor-empty-config';empty.mkdir(parents=True,exist_ok=True)
    os.environ['KAGGLE_CONFIG_DIR']=str(empty)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate()
    response=api.kernels_push(str(KERNEL),acc='NvidiaTeslaT4',timeout='7200',no_run=False)
    result=json.loads(str(response));result.update(private=True,production_default=False)
    save('submission.json',result);save('submission-progress.json',dict(phase='accepted_retry',previous_version=version))
    print(json.dumps(result))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','submit','retry-failed','status','logs','collect','watch']);args=parser.parse_args()
    try:{'prepare':prepare,'submit':submit,'retry-failed':retry_failed,'status':status,'logs':logs,'collect':collect,'watch':watch}[args.action]()
    except Exception as exc:
        # Never serialize SDK request headers or raw credential-related errors.
        error=dict(action=args.action,error_type=type(exc).__name__)
        response=getattr(exc,'response',None)
        if response is not None:
            error['http_status']=response.status_code
            try:
                message=response.json().get('message','')
                if isinstance(message,str):
                    for name in ('KAGGLE_API_TOKEN','RENDER_API_KEY'):
                        value=os.environ.get(name)
                        if value:message=message.replace(value,'[redacted]')
                    message=re.sub(r'(?:KGAT_|rnd_)[A-Za-z0-9_\-]+','[redacted]',message)
                    message=re.sub(r'https?://\S+','[URL omitted]',message)
                    error['server_message']=message[:500]
            except (ValueError,AttributeError):pass
        save('last-error.json',error)
        print(json.dumps(error));raise SystemExit(1)


if __name__=='__main__':main()
