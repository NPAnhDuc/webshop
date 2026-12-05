"""Explain offline retrieval misses using real search frames, without model calls.

Unfiltered ranks are diagnostic only: never feed inactive/private records to RAG.
Run before editing retrieval, then use --baseline-file for the same cohort.
"""
import argparse
import inspect
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
os.environ['PYTHON_DOTENV_DISABLED'] = '1'


def audit(event, args):
    if event not in ('open', 'os.listdir', 'os.scandir') or not args:
        return
    if not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = Path(os.fsdecode(args[0])).resolve()
    if path == ROOT / 'evaluation' or (ROOT / 'evaluation') in path.parents or path in (
            ROOT / '.env', ROOT / 'render-env.local.txt'):
        raise PermissionError('57: forbidden path blocked')


sys.addaudithook(audit)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import probe_bound_generic as bound
from shopbot import grounded_rag, retrieval


def ranking(chunks, scores, target):
    if len(chunks) != len(scores):
        return []
    order = sorted(range(len(chunks)), key=lambda i: float(scores[i]), reverse=True)
    matches = [dict(rank=rank, score=round(float(scores[i]), 6),
                    chunk_id=chunks[i]['chunk_id'])
               for rank, i in enumerate(order, 1) if chunks[i].get('document_id') == target]
    return matches


def inspect_search(question, role, target, **kwargs):
    """Observe the production implementation; do not duplicate its scoring math."""
    snapshots = []
    captured = {}
    previous_line = None
    source_lines, first_line = inspect.getsourcelines(retrieval.search)

    def source(line):
        return source_lines[line - first_line].strip() if line and first_line <= line < first_line + len(source_lines) else None

    def trace(frame, event, arg):
        nonlocal previous_line
        if frame.f_code is not retrieval.search.__code__:
            return None
        values = frame.f_locals
        if 'documents' in values:
            ids = sorted({d.get('document_id', d.get('source', '')) for d in values['documents']})
            if not snapshots or ids != snapshots[-1]['documents']:
                snapshots.append(dict(after_line=previous_line, documents=ids,
                                      target_present=target in ids, code=source(previous_line)))
        previous_line = frame.f_lineno
        if event == 'return':
            for name in ('chunks', 'scores', 'sparse', 'lexical', 'candidates'):
                if name in values:
                    captured[name] = values[name]
        return trace

    old_trace = sys.gettrace()
    sys.settrace(trace)
    try:
        found = retrieval.search(question, role, **kwargs)
    finally:
        sys.settrace(old_trace)
    chunks = captured.get('chunks', [])
    tfidf = ranking(chunks, captured.get('scores', []), target)
    bm25 = ranking(chunks, captured.get('sparse', []), target)
    filters = []
    for before, after in zip(snapshots, snapshots[1:]):
        if before['target_present'] and not after['target_present']:
            filters.append(dict(kind='document_filter', line=after['after_line'], code=after['code']))
    if tfidf and target not in {d.get('document_id') for d in found}:
        if max(r['score'] for r in tfidf) <= .08:
            filters.append(dict(kind='tfidf_threshold', rule='TF-IDF > 0.08', observed=max(r['score'] for r in tfidf)))
        elif min(r['rank'] for r in tfidf) > (48 if kwargs.get('scope') is not None else 12):
            filters.append(dict(kind='candidate_limit', rule='48 scoped / 12 unscoped chunks'))
        else:
            filters.append(dict(kind='returned_top_k', rule=kwargs.get('top_k', 6)))
    return dict(doc_types=kwargs.get('doc_types'), categories=kwargs.get('categories'),
                scope=kwargs.get('scope'), historical=kwargs.get('historical', False),
                top_k=kwargs.get('top_k', 6), lexical_query=captured.get('lexical'),
                returned=[{k: d.get(k) for k in ('document_id', 'chunk_id', 'score',
                          'lexical_score', 'bm25_score', 'retrieval')} for d in found],
                tfidf=tfidf, bm25=bm25, exclusions=filters,
                document_stages=snapshots), found


def diagnose(row, documents):
    calls = []
    result_holder = {}
    real_answer = grounded_rag.answer

    def answer(*args, **kwargs):
        result = real_answer(*args, **kwargs)
        result_holder.update(result)
        return result

    def search(question, role, **kwargs):
        info, found = inspect_search(question, role, row['tech_document_id'], **kwargs)
        calls.append(info)
        return found

    with patch.object(grounded_rag, 'answer', answer), patch.object(grounded_rag, 'search', search):
        record = bound.probe_case(row, documents)
    # Remove all optional filters and active-version/audience filtering only for
    # a diagnostic rank. Preserve the real corpus and the real sparse scorers.
    with patch.object(retrieval, 'active_documents', lambda docs, *_: docs):
        raw, _ = inspect_search(grounded_rag.spell_out(row['question']), row['role'],
                                row['tech_document_id'], db_path=bound.DB,
                                as_of=bound.TODAY, top_k=12)
    target = row['tech_document_id']
    broader = next((c for c in calls if {'product', 'glossary', 'buying_guide'} <= set(c['doc_types'] or [])), None)
    selected = broader or (calls[0] if calls else None)
    if not calls:
        cause = 'b'
    elif not broader and any('product' in (c['doc_types'] or []) and
                             set(c['doc_types']) - {'product', 'glossary', 'buying_guide'} for c in calls):
        cause = 'a'
    elif target in record['after_expansion']:
        cause = 'recovered'
    elif raw['tfidf'] and max(r['score'] for r in raw['tfidf']) > .08:
        cause = 'c'
    else:
        cause = 'd'
    from shopbot.route_guard import OFF_TOPIC
    guard_match = OFF_TOPIC.search(retrieval.normalize(row['question']))
    return dict(id=row['id'], target=target, cause=cause, record=record,
                has_expansion=broader is not None, searches=calls, unfiltered=raw,
                selected_search=selected, trace=result_holder.get('trace', []),
                action=result_holder.get('basic_action'),
                method=result_holder.get('rag', {}).get('method'),
                off_topic_match=guard_match[0] if guard_match else None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-file', type=Path, help='Diagnose original misses even after a fix')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    with patch.dict(os.environ, dict(VI_EMBEDDING_URL='', VI_UNDERSTANDING_URL='',
                                    RAG_RERANK='0', RAG_EVIDENCE_RERANK='0')):
        probe = bound.run_probe()
        if args.baseline_file:
            cohort = {r['id'] for r in json.loads(args.baseline_file.read_text(encoding='utf-8'))['misses']}
        else:
            cohort = {r['id'] for r in probe['records'] if r['kind'] == 'thieu' and
                      r['target'] not in r['after_expansion']}
        rows = json.loads(bound.QUESTIONS.read_text(encoding='utf-8'))
        documents = json.loads(bound.MANIFEST.read_text(encoding='utf-8'))
        report = dict(summary=probe['summary'], misses=[diagnose(row, documents)
                      for row in rows if row['id'] in cohort])
        if args.baseline_file:
            original = {r['id']: r for r in json.loads(args.baseline_file.read_text(encoding='utf-8'))['misses']}
            for row in report['misses']:
                row['current_cause'] = row['cause']
                row['cause'] = original[row['id']]['cause']
                row['recovered_after_expansion'] = row['target'] in row['record']['after_expansion']
                row['recovered_at_selector'] = row['target'] in row['record']['selector']
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(output + '\n', encoding='utf-8')
        print(json.dumps(dict(summary=report['summary'], causes={c: sum(r['cause'] == c for r in report['misses'])
                         for c in ('a', 'b', 'c', 'd', 'recovered')}), ensure_ascii=False, indent=2))
    else:
        print(output)


if __name__ == '__main__':
    main()
