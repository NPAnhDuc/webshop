"""Live tool/argument/latency evaluation for the admin LangGraph prototype."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sys
import time
import requests

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'AI'))
from shopbot.analytics_agent import build_analytics_graph,invoke_analytics


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--questions',default=str(Path(__file__).with_name('questions.json')))
    parser.add_argument('--database',default=str(ROOT/'AI/data/business_sql/scenario_v1/shop.sqlite'))
    parser.add_argument('--charts',default=str(ROOT/'outputs/admin-agent/charts'))
    parser.add_argument('--model',default='qwen3:4b')
    parser.add_argument('--base-url',default='http://localhost:11434')
    parser.add_argument('--report',default='')
    args=parser.parse_args()
    bank=json.loads(Path(args.questions).read_text(encoding='utf-8'))
    if not isinstance(bank.get('cases'),list) or not bank['cases']:
        raise SystemExit('questions.json must contain a nonempty cases array')
    try:
        response=requests.get(args.base_url.rstrip('/')+'/api/tags',timeout=2)
        response.raise_for_status()
        available=[m.get('name','') for m in response.json().get('models',[])]
        if args.model not in available:
            print('ERROR '+json.dumps({'error_type':'model_unavailable','message':'Model tag is not present in local Ollama','requested_model':args.model,'available_models':available},ensure_ascii=False))
            return 2
    except requests.RequestException:
        print('ERROR '+json.dumps({'error_type':'ollama_unreachable','message':'Cannot connect to local Ollama; start Ollama before live evaluation','base_url':args.base_url},ensure_ascii=False))
        return 2
    graph=build_analytics_graph(args.database,args.charts,model_name=args.model,base_url=args.base_url)
    results=[];errors=Counter()
    for case in bank['cases']:
        started=time.perf_counter()
        try:
            output=invoke_analytics(graph,case['question'],thread_id='eval-'+case['id']+'-'+str(time.time_ns()))
            elapsed=(time.perf_counter()-started)*1000
            calls=output['executed_calls']
            selected=next((c for c in calls if c['tool']==case['tool']),None)
            tool_ok=selected is not None
            params_ok=bool(selected) and all(selected['arguments'].get(k)==v for k,v in case['required_parameters'].items())
            if not calls: error_type='no_tool_call'
            elif any(c['error'] for c in calls): error_type='tool_error'
            elif not tool_ok: error_type='wrong_tool'
            elif not params_ok: error_type='wrong_parameters'
            else: error_type=''
            if error_type: errors[error_type]+=1
            row=dict(id=case['id'],group_expected=case['group'],group_actual=output['group'],
                     group_correct=output['group']==case['group'],
                     tool_expected=case['tool'],tools_actual=[c['tool'] for c in calls],
                     required_parameters=case['required_parameters'],
                     actual_arguments=selected['arguments'] if selected else None,
                     tool_correct=tool_ok,parameters_correct=params_ok,latency_ms=round(elapsed,1),
                     errors=output['errors'],error_type=error_type or None)
        except Exception as exc:
            elapsed=(time.perf_counter()-started)*1000
            errors['runtime_error']+=1
            row=dict(id=case['id'],group_expected=case['group'],tool_expected=case['tool'],
                     tool_correct=False,parameters_correct=False,latency_ms=round(elapsed,1),
                     error_type='runtime_error',error=str(exc)[:300])
        results.append(row)
        print(json.dumps(row,ensure_ascii=False))
    n=len(results)
    report=dict(created_at=datetime.now().astimezone().isoformat(),model=args.model,total=n,
                group_accuracy=sum(r.get('group_correct',False) for r in results)/n,
                tool_accuracy=sum(r.get('tool_correct',False) for r in results)/n,
                parameter_accuracy=sum(r.get('parameters_correct',False) for r in results)/n,
                mean_latency_ms=round(sum(r['latency_ms'] for r in results)/n,1),
                errors_by_type=dict(errors),results=results)
    print('SUMMARY '+json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False))
    if args.report: Path(args.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':raise SystemExit(main())
