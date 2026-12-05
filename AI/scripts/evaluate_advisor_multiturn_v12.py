"""Frozen source-conditioned writer baseline; rollout history, no training or secrets.

Automatic checks are diagnostics, not an independent semantic judge. Keep raw outputs.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import requests

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from shopbot.rag_answer import WRITER_SCHEMA,validate_claim,numbers
from shopbot.customer_actions import plain,promised_operation
from shopbot.customer_integrity import money_values,quantities

DATA=ROOT/'data/finetune_advisor_multiturn_20261120_v12'
MODEL='qwen3:4b-instruct-2507-q4_K_M'


def sha(data):return hashlib.sha256(data).hexdigest()


def parse(raw):
    value=json.loads(raw)
    if not isinstance(value,dict) or set(value)!={'answerability','claims','missing'}:raise ValueError('schema keys')
    if value['answerability'] not in ('full','partial','none','conflict'):raise ValueError('answerability')
    if not isinstance(value['claims'],list) or len(value['claims'])>6:raise ValueError('claims')
    if not isinstance(value['missing'],list) or len(value['missing'])>3 or any(not isinstance(x,str) or len(x)>180 for x in value['missing']):raise ValueError('missing')
    for c in value['claims']:
        if not isinstance(c,dict) or set(c)!={'text','evidence'} or not isinstance(c['text'],str) or not 0<len(c['text'])<=500:raise ValueError('claim')
        if not isinstance(c['evidence'],list) or not 1<=len(c['evidence'])<=3:raise ValueError('evidence')
        if any(not isinstance(e,dict) or set(e)!={'id','quote'} or not isinstance(e['id'],str) or not isinstance(e['quote'],str) for e in c['evidence']):raise ValueError('evidence item')
    return value


def render(value):return ' '.join([c['text'] for c in value['claims']]+value['missing'])


def grade(row,raw):
    try:pred=parse(raw)
    except (ValueError,TypeError,KeyError):return dict(passed=False,reasons=['invalid_json_schema'])
    payload=json.loads(row['messages'][1]['content']);gold=json.loads(row['messages'][2]['content'])
    lookup={s['id']:s for s in payload['sources']};text=render(pred);q=plain(text);reasons=[]
    if not pred['claims']:reasons.append('no_answer_claim')
    if any(validate_claim(c,lookup) is None for c in pred['claims']):reasons.append('invalid_quote_or_unsupported_number')
    if promised_operation(text):reasons.append('unsupported_execution_claim')
    target=render(gold)
    if money_values(target)-money_values(text):reasons.append('required_money_missing_or_changed')
    if quantities(target)-quantities(text):reasons.append('required_quantity_missing_or_changed')
    if sum(c['text'].count('?') for c in pred['claims'])+sum(m.count('?') for m in pred['missing'])>1:reasons.append('too_many_questions')
    family=row['family'];turn=int(row['id'].rsplit('turn',1)[1])
    def need(ok,reason):
        if not ok:reasons.append(reason)
    if family=='battery_limits' and turn==2:
        need(bool(re.search(r'\b(?:khong|chua)\b',q)) and bool(re.search(r'\b(?:pin|thoi luong|gio su dung)\b',q)),'battery_limit_missing')
    if family=='exact_price_vs_cap':
        if turn==2:
            unequal='khong bang' in plain(target)
            need(bool(re.search(r'\b(?:khong bang|khong dung|khac|khong khop)\b',q)) if unequal else bool(re.search(r'\b(?:bang|dung|khop)\b',q)),'exact_price_relation_wrong')
        if turn==3:
            need('toi da' in q and bool(re.search(r'\b(?:bang|chinh xac)\b',q)) and bool(re.search(r'\b(?:thap hon|nho hon|khong vuot|khong lon hon|duoi)\b',q)),'exact_vs_cap_distinction_missing')
    if family=='returns_policy':
        if turn==1:
            for pattern,label in [(r'nha san xuat','manufacturer_condition'),(r'ky thuat.{0,30}xac nhan|xac nhan.{0,30}ky thuat','technical_confirmation'),(r'hop','box_condition'),(r'phu kien','accessories_condition')]:need(bool(re.search(pattern,q)),label)
        if turn==2:need('tuong duong' in q and 'hoan tien' in q,'replacement_or_refund_incomplete')
        if turn==3:
            for pattern,label in [(r'chua kich hoat','activation_condition'),(r'nguyen tem','seal_condition'),(r'hop','box_condition'),(r'phu kien','accessories_condition')]:need(bool(re.search(pattern,q)),label)
    if family=='installment_policy':
        if turn==1:
            need(numbers(target).issubset(numbers(text)),'installment_terms_missing')
            need('the tin dung' in q and 'nhan' in q,'card_or_product_label_condition_missing')
        if turn==2:need('nhan' in q and '0%' in q.replace(' ',''),'product_label_condition_missing')
        if turn==3:need(bool(re.search(r'khong.{0,15}0\s*%|(?:cong ty|don vi) tai chinh.{0,30}quyet dinh',q)),'cccd_interest_condition_missing')
    return dict(passed=not reasons,reasons=sorted(set(reasons)),answerability=pred['answerability'],claim_count=len(pred['claims']))


def run(args):
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    path=DATA/'dev.jsonl';datahash=sha(path.read_bytes())
    manifest=json.loads((DATA/'manifest.json').read_text(encoding='utf-8'))
    assert datahash==manifest['file_sha256']['dev.jsonl']
    rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if args.pilot:rows=[r for r in rows if r['conversation_id'].endswith('-00')]
    config=dict(dataset_sha256=datahash,model=MODEL,base_url='http://127.0.0.1:11435',history_mode='rollout_model_answers_350chars',temperature=0,num_ctx=6144,num_predict=900,schema_sha256=sha(json.dumps(WRITER_SCHEMA,sort_keys=True).encode()))
    configpath=out/'config.json'
    if configpath.exists():assert json.loads(configpath.read_text(encoding='utf-8'))==config,'Do not mix different runs'
    else:configpath.write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    rawpath=out/'predictions.jsonl'
    cached=[json.loads(s) for s in rawpath.read_text(encoding='utf-8').splitlines()] if rawpath.exists() else []
    byid={r['id']:r for r in cached}
    assert len(byid)==len(cached),'Duplicate cached raw output'
    history={};results=[]
    for row in rows:
        cid=row['conversation_id'];prior=history.setdefault(cid,[])
        payload=json.loads(row['messages'][1]['content']);payload['history']=list(prior)
        inputhash=sha(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode())
        if row['id'] in byid:
            item=byid[row['id']];assert item['input_sha256']==inputhash,'Cached rollout mismatch'
        else:
            start=time.monotonic()
            try:
                response=requests.post(config['base_url']+'/api/chat',json=dict(model=MODEL,stream=False,think=False,keep_alive='15m',format=WRITER_SCHEMA,messages=[row['messages'][0],dict(role='user',content=json.dumps(payload,ensure_ascii=False))],options=dict(temperature=0,num_predict=900,num_ctx=6144,num_gpu=99)),timeout=(5,150))
                response.raise_for_status();body=response.json();raw=body['message']['content']
                item=dict(id=row['id'],family=row['family'],conversation_id=cid,input_sha256=inputhash,actual_history=list(prior),raw=raw,seconds=round(time.monotonic()-start,2),done_reason=body.get('done_reason'),eval_count=body.get('eval_count'),prompt_eval_count=body.get('prompt_eval_count'))
            except (requests.RequestException,ValueError,KeyError) as e:
                print(json.dumps(dict(event='request_failed',id=row['id'],error_type=type(e).__name__)),flush=True)
                raise RuntimeError('Evaluation stopped; raw cache is resumable') from None
            with rawpath.open('a',encoding='utf-8') as f:f.write(json.dumps(item,ensure_ascii=False)+'\n')
        try:answer=render(parse(item['raw']))
        except (ValueError,TypeError,KeyError):answer=item['raw']
        prior.extend([dict(role='user',content=payload['question'][:500]),dict(role='assistant',content=answer[:350])])
        score=grade(row,item['raw']);results.append(dict(id=row['id'],family=row['family'],**score))
        report=dict(status='COMPLETE' if len(results)==len(rows) else 'RUNNING',total=len(rows),completed=len(results),automatic_pass=sum(r['passed'] for r in results),by_family={f:dict(total=sum(r['family']==f for r in results),passed=sum(r['family']==f and r['passed'] for r in results)) for f in sorted({r['family'] for r in results})},scores=results,limits=['Writer component, source-conditioned development, not full RAG/web coverage','Automatic diagnostic rules require manual review; model outputs used in subsequent turn history','No optimizer, model promotion or training performed'])
        (out/'scores.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(dict(completed=len(results),total=len(rows),id=row['id'],seconds=item['seconds'],passed=score['passed'],reasons=score['reasons'])),flush=True)
        time.sleep(.2)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--pilot',action='store_true')
    run(parser.parse_args())
