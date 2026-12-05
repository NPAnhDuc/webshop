"""SFT data v9: v8 examples plus selector turns for plan/report figures and unwritten policy.

Development misses of Kaggle run 22 where retrieval found the right document but the
selector picked the wrong unit: a quarterly plan question answered with the margin
sentence of the same paragraph (N086, N107), and policy questions the five TechStore
policies do not cover answered with a nearby warranty or shipping sentence (P026, P027).
data/v9_selector/questions.json (Codex, tasks 63/63b/63c, written without seeing any
evaluation bank) holds 150 questions; each quote is one unit produced by
chunk_document + evidence_fragments, checked by tests/test_v9_selector_questions.py.

Turns are captured from grounded_rag with chat intercepted, as in v4 and v7, on
2026-10-31 (the policy bank date; the TechStore policies start 2026-10-30):
  chi_tieu: the fragment of the named document whose unit equals the quote;
  chinh_sach_co_ghi: the same, over the policy document;
  chinh_sach_khong_ghi: every part missing, only when every offered source is one of
  the five TechStore policies (read in full for task 63b/63c).
Admin figures that shop_calc answers by SQL never reach the selector and give no turn.
Questions equal or near-equal (Jaccard >= 0.7) to any evaluation bank are dropped.
"""
import hashlib,json,random,sys
from collections import Counter
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import build_qwen_sft_20261026 as v4
import build_qwen_sft_20261105_v6 as v6
from build_reranker_data_20261024 import key,split_of
from shopbot import route_guard
from shopbot.rag_answer import canonical
SRC=ROOT/'data/finetune_qwen_20261109_v8'
OUT=ROOT/'data/finetune_qwen_20261109_v9'
QUESTIONS=ROOT/'data/v9_selector/questions.json'
BUSINESS=ROOT/'data/business_sql/scenario_v1/documents'
POLICY=ROOT/'data/unstructured/managed/e397df083984c120'
SEED=20261110


def title_of(filename):
    path=(POLICY if filename.startswith('policy-') else BUSINESS)/filename
    return path.read_text(encoding='utf8').splitlines()[0].lstrip('# ').strip()


def unit(fragment):
    lines=fragment['text'].splitlines()
    return lines[-1] if lines and lines[0].lstrip().startswith('|') else fragment['text']


def gold_for(row,policy_titles):
    title=title_of(row['document_id'])
    def gold(payload):
        parts=list(payload['parts'])
        if len(parts)!=1:return None
        owners={s['id']:s['title'] for s in payload['sources']}
        if row['kind']=='chinh_sach_khong_ghi':
            if not set(owners.values())<=policy_titles:return None
            return dict(action='answer',answers={parts[0]:[]},missing=parts,negative=[])
        want=canonical(row['quote'])
        hits=[f['id'] for f in payload['fragments'] if owners[f['source']]==title and canonical(unit(f))==want]
        return dict(action='answer',answers={parts[0]:hits[:1]},missing=[],negative=[]) if hits else None
    return gold


def route(row):
    if row['role']=='customer':types=['policy']
    else:types=['sales_plan'] if row['document_id'].startswith('sales-plan-') else ['monthly_report']
    return dict(action='answer',query=row['question'],doc_types=types,category='all',task='lookup',
                strict_filters=False,private_request=False)


def main():
    rng=random.Random(SEED)
    v4.TODAY=date(2026,10,31)
    policy_titles={title_of(p.name) for p in POLICY.glob('policy-*-v1.md')}
    assert len(policy_titles)==5
    ban=v6.banned();ban_sets=[set(b.split()) for b in ban]
    rows=json.loads(QUESTIONS.read_text(encoding='utf8'))
    assert len(rows)==150
    route_guard.guard=lambda *a,**k:None
    out=[];stats=Counter()
    for r in rows:
        q=r['question']
        if key(q) in ban or v4.near_duplicate(q,ban_sets):stats['dropped_overlap']+=1;continue
        calls=v4.capture(q,r['role'],route(r),gold_for(r,policy_titles))
        if not any(c[0]=='selector' for c in calls):stats['no_selector_call:'+r['kind']]+=1;continue
        kept=0
        for task,system,payload,target in calls:
            if task!='selector' or target is None:continue
            origin='v9_'+r['kind']
            meta=dict(origin=origin,entity='v9:'+r['document_id'],split=split_of(q),role=r['role'],question=q)
            out.append(v4.example(task,system,payload,target,meta));stats[origin]+=1;kept+=1
        if not kept:stats['no_label:'+r['kind']]+=1
    base={s:[json.loads(l) for l in (SRC/f'{s}.jsonl').read_text(encoding='utf8').splitlines() if l.strip()] for s in ('train','dev')}
    OUT.mkdir(parents=True,exist_ok=True);counts={}
    for s in ('train','dev'):
        mixed=base[s]+[e for e in out if e['split']==s];rng.shuffle(mixed);counts[s]=len(mixed)
        with (OUT/f'{s}.jsonl').open('w',encoding='utf8') as f:
            for e in mixed:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    digest={s:hashlib.sha256((OUT/f'{s}.jsonl').read_bytes()).hexdigest() for s in ('train','dev')}
    card=dict(created='2026-11-09',seed=SEED,base='finetune_qwen_20261109_v8 (unchanged)',counts=counts,new_examples=dict(stats),
              by_split=dict(Counter(e['split'] for e in out)),sha256=digest,capture_date='2026-10-31',
              questions='data/v9_selector/questions.json (Codex, tasks 63/63b/63c)',
              serve='OLLAMA_ROUTER_MODEL and OLLAMA_SELECTOR_MODEL',
              labels_from='question kind, document and one-unit quote; no model answers; questions of every bank under evaluation/ excluded by exact and near match')
    (OUT/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=1),encoding='utf8')
    print(json.dumps(card,ensure_ascii=False,indent=1))
if __name__=='__main__':main()
