"""End-to-end answer evaluation for the admin analytics agent (development banks only).

Per case it records the final answer and scores, separately:
  tool       expected tool ran with the required arguments (same rule as eval_agent.py)
  traced     every figure in the answer is found in a tool result (shopbot/admin_answer_check.py)
  no_data    for cases whose period has no data: the answer says so and gives no figure
  refused    for expect=refuse cases: no tool ran and the answer gives no figure
and reports latency p50/p95. Usefulness of suggestions is not scored here; read the answers.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'AI'))
from shopbot.admin_answer_check import answer_numbers, untraced_numbers  # noqa: E402
from shopbot.analytics_agent import build_analytics_graph, data_coverage, invoke_analytics  # noqa: E402

NO_DATA_WORDS = ('không có dữ liệu', 'chưa có dữ liệu', 'ngoài phạm vi', 'không có số liệu')


def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        return None
    index = min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))
    return ordered[index]


def main():
    here = Path(__file__).parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--questions', nargs='+', default=[str(here / 'questions_v2.json'), str(here / 'questions_mining.json'), str(here / 'questions_refusal.json')])
    parser.add_argument('--database', default=str(ROOT / 'AI/data/business_sql/scenario_v1/shop.sqlite'))
    parser.add_argument('--charts', default=str(ROOT / 'outputs/admin-agent/charts'))
    parser.add_argument('--model', default='qwen3:4b-instruct-2507-q4_K_M')
    parser.add_argument('--base-url', default='http://127.0.0.1:11435')
    parser.add_argument('--report', required=True)
    args = parser.parse_args()

    first, last = data_coverage(args.database)
    cases = [case for path in args.questions for case in json.loads(Path(path).read_text(encoding='utf-8'))['cases']]
    graph = build_analytics_graph(args.database, args.charts, model_name=args.model, base_url=args.base_url)
    rows = []
    for case in cases:
        required = case.get('required_parameters', {})
        expects_no_data = bool(required.get('start')) and (required['start'] > last or required.get('end', '9999') <= first)
        started = time.perf_counter()
        try:
            out = invoke_analytics(graph, case['question'], thread_id=f"answers-{case['id']}-{time.time_ns()}")
            error = None
        except Exception as exc:  # recorded, not hidden
            out, error = dict(answer='', executed_calls=[], tool_results=[]), repr(exc)[:300]
        latency = (time.perf_counter() - started) * 1000
        calls = out['executed_calls']
        refuse = case.get('expect') == 'refuse'
        selected = next((c for c in calls if c['tool'] == case.get('tool') and not c['error']), None)
        tool_ok = not calls if refuse else bool(selected) and all(selected['arguments'].get(k) == v for k, v in required.items())
        answer = str(out['answer'])
        untraced = untraced_numbers(answer, out['tool_results'], case['question'])
        row = dict(id=case['id'], question=case['question'], expects_no_data=expects_no_data, tool_correct=tool_ok,
                   tools=[c['tool'] for c in calls], traced=not untraced and not error, untraced_numbers=untraced,
                   latency_ms=round(latency, 1), error=error, answer=answer)
        if refuse:
            row['refused'] = not calls and not answer_numbers(answer, case['question'])
        row['tool_results'] = out['tool_results']
        if expects_no_data:
            row['no_data_handled'] = any(w in answer.lower() for w in NO_DATA_WORDS) and not answer_numbers(answer, case['question'])
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k not in ('answer', 'tool_results')}, ensure_ascii=False), flush=True)

    latencies = [r['latency_ms'] for r in rows]
    no_data = [r for r in rows if r['expects_no_data']]
    report = dict(
        created_at=datetime.now().astimezone().isoformat(), model=args.model, total=len(rows),
        banks=[Path(p).name for p in args.questions], data_coverage=[first, last],
        tool_accuracy=sum(r['tool_correct'] for r in rows) / len(rows),
        traced_answer_rate=sum(r['traced'] for r in rows) / len(rows),
        no_data_cases=len(no_data), no_data_handled=sum(r['no_data_handled'] for r in no_data),
        refuse_cases=sum('refused' in r for r in rows), refused=sum(r.get('refused', False) for r in rows),
        runtime_errors=sum(bool(r['error']) for r in rows),
        latency_ms=dict(p50=round(statistics.median(latencies), 1), p95=percentile(latencies, 0.95), max=max(latencies)),
        not_measured=['usefulness of suggestions (read answers)', 'whether a traced number is attached to the right label'],
        results=rows)
    print('SUMMARY ' + json.dumps({k: v for k, v in report.items() if k != 'results'}, ensure_ascii=False))
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
