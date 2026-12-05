"""Selector v2 data (v7): v6 data plus selector turns for questions about one product.

Kaggle run 22 traced three development misses to the catalog-first pass
(grounded_rag: "catalog answered, model articles not offered"): the selector
accepted a product record that does not hold the asked fact, so the technical
article was never offered. data/v7_selector/questions.json (Codex, task 54/54b)
pairs each question with the record and, for "thieu", the article and quote.
Turns are captured from grounded_rag with chat intercepted, as in v4:
  thieu, catalog pass: every part missing;
  thieu, full pass: the article fragments inside the quote;
  doi_chung: the record line equal to the quote.
Questions equal or near-equal (Jaccard >= 0.7) to any evaluation bank are dropped.
"""
import hashlib,json,random,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import build_qwen_sft_20261026 as v4
from build_qwen_sft_20261105_v6 import banned
from build_reranker_data_20261024 import key,split_of
from shopbot import grounded_rag,route_guard
from shopbot.rag_answer import canonical
SRC=ROOT/'data/finetune_qwen_20261105_v6'
OUT=ROOT/'data/finetune_qwen_20261106_v7'
QUESTIONS=ROOT/'data/v7_selector/questions.json'
MANIFEST=ROOT/'data/unstructured/managed/e397df083984c120/manifest.json'
SEED=20261106


def gold_for(row,titles):
    """Selector target per pass; None where the payload cannot be labelled."""
    catalog,article=titles[row['catalog_document_id']],titles.get(row['tech_document_id'])
    quote=canonical(row['quote'])
    def gold(payload):
        owners={s['id']:s['title'] for s in payload['sources']}
        parts=list(payload['parts'])
        if set(owners.values())=={catalog}:
            if row['kind']=='thieu':return dict(action='answer',answers={p:[] for p in parts},missing=parts,negative=[])
            if len(parts)!=1:return None
            hits=[f['id'] for f in payload['fragments'] if owners[f['source']]==catalog and canonical(catalog+': '+f['text'])==quote]
            return dict(action='answer',answers={parts[0]:hits[:1]},missing=[],negative=[]) if hits else None
        if row['kind']!='thieu' or len(parts)!=1 or article not in owners.values():return None
        hits=[f['id'] for f in payload['fragments'] if owners[f['source']]==article and len(canonical(f['text']))>=20 and canonical(f['text']) in quote]
        return dict(action='answer',answers={parts[0]:hits[:3]},missing=[],negative=[]) if hits else None
    return gold


def route():
    # Run 22 routed all three misses as answer/product, not strict.
    return lambda q:dict(action='answer',query=q,doc_types=['product'],category='all',task='lookup',strict_filters=False,private_request=False)


def main():
    rng=random.Random(SEED)
    titles={}
    for d in json.loads(MANIFEST.read_text(encoding='utf8')):titles[d['document_id']]=d['title']
    ban=banned();ban_sets=[set(b.split()) for b in ban]
    rows=json.loads(QUESTIONS.read_text(encoding='utf8'))
    route_guard.guard=lambda *a,**k:None
    out=[];stats=Counter()
    for r in rows:
        q=r['question']
        if key(q) in ban or v4.near_duplicate(q,ban_sets):stats['dropped_overlap']+=1;continue
        calls=[c for c in v4.capture(q,r['role'],route()(q),gold_for(r,titles)) if c[0]=='selector']
        meta=dict(entity=r['catalog_document_id'],split=split_of(r['catalog_document_id']),role=r['role'],question=q)
        kept=0
        for task,system,payload,target in calls:
            if target is None:continue
            full=set(s['title'] for s in payload['sources'])!={titles[r['catalog_document_id']]}
            origin='v7_'+r['kind']+('_article' if full else '_catalog')
            out.append(v4.example(task,system,payload,target,dict(meta,origin=origin)));stats[origin]+=1;kept+=1
        if not kept:stats['no_example:'+r['kind']]+=1
        # Where the article never reaches the selector, retrieval (not the selector) is the gap.
        if r['kind']=='thieu' and not any(c[3] is not None and set(s['title'] for s in c[2]['sources'])!={titles[r['catalog_document_id']]} for c in calls):
            stats['thieu_without_article_turn']+=1
    base={s:[json.loads(l) for l in (SRC/f'{s}.jsonl').read_text(encoding='utf8').splitlines() if l.strip()] for s in ('train','dev')}
    OUT.mkdir(parents=True,exist_ok=True);counts={}
    for s in ('train','dev'):
        mixed=base[s]+[e for e in out if e['split']==s];rng.shuffle(mixed);counts[s]=len(mixed)
        with (OUT/f'{s}.jsonl').open('w',encoding='utf8') as f:
            for e in mixed:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    digest={s:hashlib.sha256((OUT/f'{s}.jsonl').read_bytes()).hexdigest() for s in ('train','dev')}
    card=dict(created='2026-11-06',seed=SEED,base='finetune_qwen_20261105_v6 (unchanged)',counts=counts,new_examples=dict(stats),
              by_split=dict(Counter(e['split'] for e in out)),sha256=digest,
              questions='data/v7_selector/questions.json (Codex, tasks 54/54b)',
              labels_from='question kind, record and article quote; no model answers; questions of every bank under evaluation/ excluded by exact and near match')
    (OUT/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=1),encoding='utf8')
    print(json.dumps(card,ensure_ascii=False,indent=1))
if __name__=='__main__':main()
