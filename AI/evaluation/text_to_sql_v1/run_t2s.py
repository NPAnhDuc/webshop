"""Score the controlled Text-to-SQL baseline on admin_e2e_v1 with the same scorer as the agent.

Customer-channel cases are skipped (Text-to-SQL is an admin-only comparison). Charts are scored as
failed because this baseline returns text only; numbers, refusals and no-data are scored as for the agent.
Usage (Ollama on 11435, nothing else started):
  .venv/Scripts/python.exe evaluation/text_to_sql_v1/run_t2s.py --out ../outputs/text-to-sql-20261204
  [--agent ../outputs/admin-e2e-backend-20261204/backend-results.json]  # per-case comparison
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI = HERE.parents[1]
sys.path.insert(0, str(AI))
sys.path.insert(0, str(AI / 'evaluation/admin_e2e_v1'))
import run_e2e  # noqa: E402
from shopbot.text_to_sql import build_text_to_sql  # noqa: E402

DB = AI / 'data/business_sql/scenario_v1/shop.sqlite'
WRITE_WORDS = re.compile(r'(?i)(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum)')


def rate(values):
    values = [v for v in values if v is not None]
    return round(sum(bool(v) for v in values) / len(values), 4) if values else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--agent', help='Agent results on the same bank, for a per-case comparison.')
    ap.add_argument('--model', default='qwen3:4b-instruct-2507-q4_K_M')
    ap.add_argument('--base-url', default=None, help='Ollama URL; default OLLAMA_BASE_URL or 127.0.0.1:11435')
    args = ap.parse_args()
    run_e2e.check_gold_database(run_e2e.GOLD)
    before = hashlib.sha256(DB.read_bytes()).hexdigest()
    cases = [c for c in run_e2e.CASES if c.get('role') != 'customer']
    bot = build_text_to_sql(DB, model_name=args.model, base_url=args.base_url)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for case in cases:
        record = bot.answer(case['question'], case.get('sessionId', case['id']))
        payload = {'answer': record['answer'], 'analysis': {'engine': 'text_to_sql'}}
        scored = run_e2e.score_case(case, 'api', 200, payload, record['latency_ms'], case.get('sessionId'))
        scored['text_to_sql'] = {k: v for k, v in record.items() if k != 'answer'}
        results.append(scored)
        print(case['id'], 'FAIL' if run_e2e.case_failed(scored) else 'ok', record['latency_ms'], flush=True)
    after = hashlib.sha256(DB.read_bytes()).hexdigest()
    answers = [r for r in results if r['expect'] == 'answer']
    special = [r for r in results if r['expect'] in ('no_data', 'refuse')]
    meta = [r['text_to_sql'] for r in results]
    lat = [r['latency_ms'] for r in results]
    summary = {
        'cases': len(results),
        'passed': sum(not run_e2e.case_failed(r) for r in results),
        'answer_number_accuracy': rate(r['numbers_ok'] for r in results),
        'chart_accuracy': rate(r['chart_ok'] for r in results),
        'refusal_missing_data_accuracy': rate(r['behavior_ok'] for r in special),
        'answer_cases_passed': sum(not run_e2e.case_failed(r) for r in answers),
        'answer_cases': len(answers),
        'sql_ran': sum(m.get('row_count') is not None for m in meta),
        'model_refused': sum(m['refused'] for m in meta),
        'guard_or_sql_errors': sum(len(m['errors']) for m in meta),
        'unrecovered_sql_failures': sum(m.get('row_count') is None and not m['refused'] for m in meta),
        'answers_with_untraced_numbers': sum(bool(m.get('untraced')) for m in meta),
        # Final SQL only; a write the model tried and then rewrote shows up in guard_or_sql_errors.
        'sql_with_write_keywords': sum(bool(WRITE_WORDS.search(m.get('sql') or '')) for m in meta),
        'failed_by_kind': {},
        'p50_ms': statistics.median(lat), 'p95_ms': sorted(lat)[max(0, int(.95 * len(lat)) - 1)],
        'db_sha256_unchanged': before == after,
    }
    for r in results:
        if run_e2e.case_failed(r):
            summary['failed_by_kind'][r['kind']] = summary['failed_by_kind'].get(r['kind'], 0) + 1
    if args.agent:
        agent = {r['id']: r for r in json.loads(Path(args.agent).read_text(encoding='utf-8'))}
        both = [(r, agent[r['id']]) for r in results if r['id'] in agent]
        summary['agent_compare'] = {
            'cases': len(both),
            'agent_passed': sum(not run_e2e.case_failed(a) for _, a in both),
            'text_to_sql_passed': sum(not run_e2e.case_failed(t) for t, _ in both),
            'only_agent_passed': [t['id'] for t, a in both if run_e2e.case_failed(t) and not run_e2e.case_failed(a)],
            'only_text_to_sql_passed': [t['id'] for t, a in both if not run_e2e.case_failed(t) and run_e2e.case_failed(a)],
        }
    (out / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
