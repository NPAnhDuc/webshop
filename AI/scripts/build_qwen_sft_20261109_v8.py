"""SFT data v8: v7 examples plus in-scope router examples that balance v6's off-topic set.

Kaggle v23 (router v6) gained off-topic validation but sent shipping, returns and hardware
questions outside, called customer questions about internal money outside instead of private,
and deferred admin reads of existing plans. v6 holds 177 outside examples against 17 policy
answers and 27 private requests, and many outside questions share words such as "giao",
"nợ", "tài khoản". The 220 questions in data/v8_router_questions/questions.json (Codex,
task 59b, written without seeing any evaluation bank) are shop questions using those words.

Labels follow the router spec, no model answers: policy -> answer over policy documents;
tech -> answer over glossary (the answer step widens it to every technical type); report ->
answer over the report, plan or pricing policy the question names; internal -> answer with
private_request, which the answer step turns into denied for customers. Anything equal or
near-equal to a question of any bank under evaluation/ is dropped, as in v6. Router-only.
"""
import hashlib,json,random,re,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import build_qwen_sft_20261026 as v4
import build_qwen_sft_20261105_v6 as v6
from build_reranker_data_20261024 import key,split_of
from shopbot import route_guard
from shopbot.retrieval import normalize
SRC=ROOT/'data/finetune_qwen_20261106_v7'
OUT=ROOT/'data/finetune_qwen_20261109_v8'
QUESTIONS=ROOT/'data/v8_router_questions/questions.json'
SEED=20261109
PLAN=re.compile(r'\b(?:ke hoach|muc tieu|chi tieu)\b')
PRICING=re.compile(r'\b(?:quy dinh gia|chinh sach gia|bien gop toi thieu|bien loi nhuan gop toi thieu)\b')


def doc_types(group,question):
    q=normalize(question)
    if group=='policy':return ['policy']
    if group=='tech':return ['glossary']
    if group=='report':return ['policy'] if PRICING.search(q) else ['sales_plan'] if PLAN.search(q) else ['monthly_report']
    return []


def route(group,question):
    return dict(action='answer',query=question,doc_types=doc_types(group,question),category='all',task='lookup',
                strict_filters=False,private_request=group=='internal')


def main():
    rng=random.Random(SEED)
    ban=v6.banned();ban_sets=[set(b.split()) for b in ban]
    rows=json.loads(QUESTIONS.read_text(encoding='utf8'))
    assert len(rows)==220 and all(r['label']==('private' if r['group']=='internal' else 'answer') for r in rows)
    route_guard.guard=lambda *a,**k:None
    out=[];stats=Counter();seen=set()
    for r in rows:
        q,role,group=r['question'],r['role'],r['group']
        if key(q) in seen:stats['dropped_repeat']+=1;continue
        seen.add(key(q))
        if key(q) in ban or v4.near_duplicate(q,ban_sets):stats['dropped_overlap']+=1;continue
        calls=[c for c in v4.capture(q,role,route(group,q),lambda payload:None) if c[0]=='router']
        if not calls:stats['no_router_call:'+group]+=1;continue
        _,system,payload,target=calls[0]
        out.append(v4.example('router',system,payload,target,dict(origin='v8_'+group,entity='route:'+('private' if group=='internal' else 'answer'),
                                                                  split=split_of(q),role=role,question=q)));stats['v8_'+group]+=1
    base={s:[json.loads(l) for l in (SRC/f'{s}.jsonl').read_text(encoding='utf8').splitlines() if l.strip()] for s in ('train','dev')}
    OUT.mkdir(parents=True,exist_ok=True);counts={}
    for s in ('train','dev'):
        rows_s=base[s]+[e for e in out if e['split']==s];rng.shuffle(rows_s);counts[s]=len(rows_s)
        with (OUT/f'{s}.jsonl').open('w',encoding='utf8') as f:
            for e in rows_s:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    digest={s:hashlib.sha256((OUT/f'{s}.jsonl').read_bytes()).hexdigest() for s in ('train','dev')}
    by_types=Counter(','.join(json.loads(e['messages'][2]['content'])['doc_types']) or '-' for e in out)
    card=dict(created='2026-11-09',seed=SEED,base='finetune_qwen_20261106_v7 (unchanged)',counts=counts,new_examples=dict(stats),
              new_doc_types=dict(by_types),sha256=digest,
              questions='data/v8_router_questions/questions.json (Codex, task 59b)',
              serve='OLLAMA_ROUTER_MODEL and OLLAMA_SELECTOR_MODEL',
              labels_from='router spec; no model answers; questions of every bank under evaluation/ excluded by exact and near match')
    (OUT/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=1),encoding='utf8')
    print(json.dumps(card,ensure_ascii=False,indent=1))
if __name__=='__main__':main()
