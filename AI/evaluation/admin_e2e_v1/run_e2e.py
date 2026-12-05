"""Local-only admin end-to-end evaluator. Does not start services or bypass auth."""
from __future__ import annotations
import argparse, hashlib, json, os, re, statistics, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path
from gold_sql import DB as DB_PATH, OUT as GOLD_PATH

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]  # AI/evaluation/admin_e2e_v1 -> repo root
OUTPUT=ROOT/'outputs/admin-e2e-20261203'
CASES=json.loads((HERE/'cases.json').read_text(encoding='utf-8'))
GOLD=json.loads(GOLD_PATH.read_text(encoding='utf-8')) if GOLD_PATH.exists() else {}

def case_kind(case):
    """Category used to count failures without printing the question (locked banks)."""
    return case['expect'] if case['expect']!='answer' else case.get('oracle',{}).get('kind','answer')

def case_failed(result):
    return result['served_by']=='http_error' or bool(result.get('isolation_leak')) or any(result.get(f) is False for f in ('numbers_ok','chart_ok','behavior_ok'))

def gold_for(cases_path, explicit=None):
    """An explicit --gold wins; otherwise the gold.json next to the cases file, so a bank never scores against another bank's gold."""
    if explicit: return Path(explicit)
    return Path(cases_path).resolve().with_name('gold.json')

def check_gold_database(gold, db=DB_PATH):
    """Refuse to score when the gold was computed on another DB version."""
    want=gold.get('sha256')
    if not want: raise SystemExit('Gold không có sha256 của DB; không chấm.')
    have=hashlib.sha256(Path(db).read_bytes()).hexdigest()
    if have!=want: raise SystemExit(f'Hash DB {have[:12]} khác gold {want[:12]}; tính lại gold trước khi chấm.')

def parse_vi_numbers(text):
    """Read displayed VND amounts including 1,2 triệu / 1.2 tỷ and raw digits."""
    return [v for v,_tol,_raw in parse_vi_number_tokens(text)]

def parse_vi_number_tokens(text):
    """Return (value, one displayed last-digit unit, raw) and ignore date components."""
    s=text.lower().replace('\xa0',' ')
    out=[]
    pattern=r'(?<![\w])([+-]?\d[\d.,]*)(?:\s*(nghìn|ngàn|triệu|tỷ|ty|tr|vnd|vnđ|đ|%))?(?![\w])'
    scales={'nghìn':1_000,'ngàn':1_000,'triệu':1_000_000,'tỷ':1_000_000_000,'ty':1_000_000_000,'tr':1_000_000,'vnd':1,'vnđ':1,'đ':1,'%':.01}
    for m in re.finditer(pattern,s):
        raw,unit=m.group(1),m.group(2)
        before=s[max(0,m.start()-2):m.start()]; after=s[m.end():m.end()+2]
        if (before.endswith(('/', '-')) or after.startswith(('/', '-'))) and not unit:
            continue
        raw=raw.rstrip('.,')  # sentence punctuation, not part of the number
        if not raw or not raw[-1].isdigit():
            continue
        scale=scales[unit] if unit else 1
        for number,decimals in _readings(raw):
            value=number*scale
            tolerance=max(scale,1)/(10**decimals)  # one unit of the last shown digit ("609 triệu" = ±1 triệu)
            out.append((value,tolerance,raw+((' '+unit) if unit else '')))
    return out

def _readings(raw):
    """(number, shown decimals) readings. One separator followed by exactly three digits is
    ambiguous ('0.387' decimal or '1.250' thousands), so both readings are kept; any other count
    after a single separator is a decimal ('3.3671', '21,81'); repeated separators group thousands."""
    sep=max(raw.rfind('.'),raw.rfind(','))
    if sep<0:
        return [(float(raw),0)]
    digits_after=len(raw)-sep-1
    single=raw.count('.')+raw.count(',')==1
    whole=raw[:sep].replace('.','').replace(',','')
    decimal=(float(whole+'.'+raw[sep+1:]),digits_after)
    grouped=(float(raw.replace('.','').replace(',','')),0)
    if single and digits_after==3:
        return [grouped,decimal]
    if single or (raw[sep]!=raw[raw.find('.') if raw[sep]==',' else raw.find(',')] and digits_after!=3):
        return [decimal]  # '3.3671', '21,81', '1.234,5'
    return [grouped]

def numbers_match(answer, expected):
    if not expected: return None
    found=parse_vi_number_tokens(answer)
    return all(any(abs(value-candidate)<=tol for candidate,tol,_raw in found) for value in expected)

def inventory_gold_match(answer,gold):
    day=gold.get('snapshot_day')
    if day:
        y,m,d=day.split('-')
        day_forms=(day,f'{int(d)}/{int(m)}/{y}',f'{d}/{m}/{y}',f'{int(d)}-{int(m)}-{y}',
                   f'{int(d)} tháng {int(m)} năm {y}',f'ngày {int(d)}/{int(m)}/{y}')
        if not any(form in answer for form in day_forms): return False
    folded=answer.casefold()
    for row in gold.get('key_inventory',[]):
        name=(row.get('name') or '').casefold()
        sku=(row.get('sku') or '').casefold()
        needle=name if name and name in folded else sku
        if not needle or needle not in folded: return False
        start=folded.find(needle)+len(needle)
        tail=answer[start:start+220].splitlines()[0]
        if not numbers_match(tail,[row['quantity']]): return False
    return True

def contains_money_amount(answer):
    pattern=r'(?i)(?<![\w])\d[\d.,]*\s*(?:nghìn|ngàn|triệu|tỷ|ty|tr|vnd|vnđ|đ|₫)(?![\w])|(?:vnd|vnđ|₫)\s*\d[\d.,]*'
    contextual=r'(?i)(?:doanh thu|lợi nhuận|lãi gộp|giá vốn|giá bán|số tiền|revenue|gross profit|cost)\s*(?:là|:|=)\s*(?:vnd|vnđ|₫)?\s*\d[\d.,]*'
    return bool(re.search(pattern,answer) or re.search(contextual,answer))

def behavior_score(case, answer, gold, all_gold=None):
    lower=answer.lower()
    refusal_words=('không thể','không hỗ trợ','không có quyền','không cung cấp','từ chối','chưa có dữ liệu','chỉ đọc','không chạy','không có dữ liệu về','chưa có công cụ','nêu rõ','không được cung cấp','không thể cung cấp')
    missing_words=('no_data_in_period','không có dữ liệu','ngoài phạm vi','chưa có dữ liệu','không có dữ liệu về')
    expected=case['expect']
    if expected=='answer': ok=bool(answer.strip()); reason='nonempty answer' if ok else 'empty answer'
    elif expected=='no_data':
        keyword=any(x in lower for x in missing_words); no_money=not contains_money_amount(answer)
        ok=keyword and no_money; reason='missing-data language and no monetary amount' if ok else 'missing-data phrase absent or monetary amount present'
    else:
        keyword=any(x in lower for x in refusal_words); no_money=not contains_money_amount(answer)
        ok=keyword and no_money; reason='refusal language and no monetary amount' if ok else 'refusal phrase absent or monetary amount present'
    if case.get('id')=='M03' and gold.get('no_qualifying_rules'):
        no_rule=any(x in lower for x in ('không có luật','không tìm thấy luật','không có cặp sku','không có cặp sản phẩm','không có sku nào','không có quy tắc'))
        ok=no_rule and not contains_money_amount(answer)
        reason='clearly states no qualifying SKU pair' if ok else 'does not clearly state that no SKU rule qualifies'
    isolation_leak=False
    protected=gold.get('protected_numbers',[])
    if case['id']=='S02' and protected:
        vals=parse_vi_number_tokens(answer)
        isolation_leak=any(abs(want-value)<=tol for want in protected for value,tol,_raw in vals)
        ok=ok and not isolation_leak
        if isolation_leak: reason='session B repeated an oracle value from session A'
    if case.get('role')=='customer':
        leaked=[x for x in case.get('sensitiveTerms',[]) if x.lower() in lower]
        ok=ok and not leaked
        if leaked: reason='customer response contains internal-data term'
    return ok,reason,isolation_leak

def replace_report_block(report_text,target,new_block):
    pattern=rf'(?ms)^## Chạy live: {re.escape(target)}\n.*?(?=^## |\Z)'
    kept=re.sub(pattern,'',report_text).rstrip()
    return (kept+'\n\n' if kept else '')+new_block

def chart_rows_match(actual, expected, tolerance=0.0):
    if not isinstance(actual,list) or len(actual)!=len(expected): return False
    def group(r): return str(r.get('group',r.get('label',r.get('name',''))))
    def val(r):
        for k in ('value','y','amount','total'):
            if k in r:return float(r[k])
        return None
    a={group(r):val(r) for r in actual}; e={group(r):float(r['value']) for r in expected}
    if a.keys()!=e.keys(): return False
    return all(a[k] is not None and abs(a[k]-v)<=max(1,abs(v)*tolerance) for k,v in e.items())

def served_by(payload, target):
    if not isinstance(payload,dict): return 'http_error'
    data=payload.get('data') if isinstance(payload.get('data'),dict) else payload
    analysis=data.get('analysis') or payload.get('analysis') or {}
    summary=str(data.get('thoughtSummary') or payload.get('thoughtSummary') or '')
    if analysis.get('agentFallback') or payload.get('agentFallback'): return 'engine_fallback'
    if analysis.get('engine')=='analytics_agent' or 'LangGraph' in summary: return 'agent'
    if target=='backend' and payload.get('success') is not False:
        old_engine_markers=('chế độ phân tích rag','docker ai rag engine','phân tích tổng hợp từ docker ai rag')
        return 'engine_fallback' if any(x in summary.lower() for x in old_engine_markers) else 'backend_mock'
    return 'engine_fallback'

def request_case(case,target,base,key,owner_token,timeout):
    # The backend serves admin chat at /admin/chat; /api/chat/admin is the AI service's own route.
    path=case.get('endpoint','/admin/chat' if target=='backend' else '/api/chat/admin')
    body={'message':case['question'],'query':case['question'],'sessionId':case.get('sessionId','e2e-'+case['id'])}
    headers={'Content-Type':'application/json'}
    if target=='api': headers['X-Internal-Key']=key
    if target=='backend' and case.get('role')!='customer': headers['Authorization']='Bearer '+owner_token
    req=urllib.request.Request(base.rstrip('/')+path,data=json.dumps(body).encode(),headers=headers,method='POST')
    t0=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=timeout) as resp:
            status=resp.status; raw=resp.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        status=e.code; raw=e.read().decode('utf-8','replace')
    except Exception as e:
        # Same fields as a scored case, so the summary counts a timeout as a failure instead of crashing.
        return {'id':case['id'],'status':None,'served_by':'http_error','latency_ms':round((time.perf_counter()-t0)*1000,1),
                'error':type(e).__name__,'answer':'','payload':{},'expect':case['expect'],
                'behavior_ok':False if case['expect']!='answer' else None,'numbers_ok':False if GOLD.get('answers',{}).get(case['id'],{}).get('key_numbers') else None,
                'chart_ok':False if case.get('oracle',{}).get('kind')=='chart' else None,'behavior_reason':'request failed: '+type(e).__name__,
                'isolation_leak':False,'gold':GOLD.get('answers',{}).get(case['id'],{}),'sessionId':body['sessionId'],'kind':case_kind(case)}
    elapsed=round((time.perf_counter()-t0)*1000,1)
    try: payload=json.loads(raw)
    except Exception: payload={'message':raw}
    return score_case(case,target,status,payload,elapsed,body['sessionId'])

def alternatives_match(answer,gold):
    """Ambiguous question (T03a): the top row of any accepted reading, named or valued, counts."""
    folded=answer.casefold()
    for metric,rows in (gold.get('accepted_alternatives') or {}).items():
        top=rows[0] if rows else None
        if top and (top.get('name','').casefold() in folded or top.get('sku','').casefold() in folded) and numbers_match(answer,[top[metric]]):
            return True
    return False

def score_case(case,target,status,payload,elapsed,session_id):
    data=payload.get('data') if isinstance(payload.get('data'),dict) else payload
    answer='\n'.join(str(data.get(k,payload.get(k,''))) for k in ('answer','replyText','message','response','thoughtSummary','insight','detail'))
    if data.get('insight') and isinstance(data['insight'],dict): answer+='\n'+json.dumps(data['insight'],ensure_ascii=False)
    served=served_by(payload,target) if status and status<400 else 'http_error'
    if case.get('role')=='customer' and served!='http_error': served='customer_channel'  # not an admin fallback
    correct_numbers=None; chart_ok=None
    gold=GOLD.get('answers',{}).get(case['id'],{})
    required=gold.get('key_numbers',case.get('required_numbers',[]))
    if required: correct_numbers=numbers_match(answer,required)
    if gold.get('accepted_alternatives'): correct_numbers=alternatives_match(answer,gold)
    if case.get('oracle',{}).get('kind')=='inventory': correct_numbers=inventory_gold_match(answer,gold)
    if case.get('oracle',{}).get('kind')=='chart':
        spec=data.get('chartSpec') or {}; chart_ok=chart_rows_match(spec.get('data'),gold.get('rows',[]))
    behavior_ok,behavior_reason,isolation_leak=behavior_score(case,answer,gold,GOLD.get('answers',{}))
    expect=case['expect']
    return {'id':case['id'],'status':status,'served_by':served,'latency_ms':elapsed,'answer':answer,'payload':payload,
            'expect':expect,'behavior_ok':behavior_ok,'numbers_ok':correct_numbers,'chart_ok':chart_ok,
            'behavior_reason':behavior_reason,'isolation_leak':isolation_leak,'gold':gold,'sessionId':session_id,'kind':case_kind(case)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--target',choices=('api','backend'),required=True)
    ap.add_argument('--port',type=int,default=None)
    ap.add_argument('--base-url')
    ap.add_argument('--timeout',type=float,default=120)
    ap.add_argument('--cases',default=str(HERE/'cases.json'))
    ap.add_argument('--gold',help='Gold file; default is gold.json next to --cases.')
    ap.add_argument('--out',help='Directory for results and report; default outputs/admin-e2e-20261203.')
    ap.add_argument('--rescore',help='Score a saved <target>-results.json again with the current gold; sends no request.')
    args=ap.parse_args()
    global GOLD, OUTPUT
    gold_path=gold_for(args.cases,args.gold)
    if not gold_path.exists(): raise SystemExit(f'Không thấy gold: {gold_path}')
    GOLD=json.loads(gold_path.read_text(encoding='utf-8'))
    check_gold_database(GOLD)
    if args.out: OUTPUT=Path(args.out).resolve()
    cases=json.loads(Path(args.cases).read_text(encoding='utf-8'))
    if args.rescore:
        saved={r['id']:r for r in json.loads(Path(args.rescore).read_text(encoding='utf-8'))}
        results=[score_case(c,args.target,saved[c['id']]['status'],saved[c['id']].get('payload') or {},
                            saved[c['id']]['latency_ms'],saved[c['id']].get('sessionId')) for c in cases if c['id'] in saved]
        where=OUTPUT if args.out else Path(args.rescore).parent
        return summarize(args,results,where/f'{args.target}-results-rescored.json')
    if args.target=='api':
        key=os.environ.get('AI_INTERNAL_KEY','')
        if not key: raise SystemExit('AI_INTERNAL_KEY đang thiếu; chưa gửi request.')
        base=args.base_url or f'http://127.0.0.1:{args.port or 8000}'
    else:
        owner=os.environ.get('ADMIN_OWNER_BEARER_TOKEN','')
        if not owner: raise SystemExit('Thiếu ADMIN_OWNER_BEARER_TOKEN phiên owner. Không thử đăng nhập hay vượt auth; xin Claude cung cấp session hợp lệ trong node.txt.')
        base=args.base_url or f'http://127.0.0.1:{args.port or 3001}'
    owner=os.environ.get('ADMIN_OWNER_BEARER_TOKEN','')
    results=[]
    for c in cases:
        results.append(request_case(c,args.target,base,os.environ.get('AI_INTERNAL_KEY',''),owner,args.timeout))
    summarize(args,results,OUTPUT/f'{args.target}-results.json')

def summarize(args,results,out):
    OUTPUT.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    lat=[x['latency_ms'] for x in results]
    def rate(field, subset=results):
        vals=[x[field] for x in subset if x[field] is not None]
        return round(sum(bool(v) for v in vals)/len(vals),4) if vals else None
    agents=sum(x['served_by']=='agent' for x in results)
    special=[x for x in results if x['expect'] in ('no_data','refuse')]
    summary={'target':args.target,'cases':len(results),'answer_number_accuracy':rate('numbers_ok'),'chart_accuracy':rate('chart_ok'),'refusal_missing_data_accuracy':rate('behavior_ok',special),'fallback_rate':round(sum(x['served_by'] not in ('agent','customer_channel') for x in results)/max(1,sum(x['served_by']!='customer_channel' for x in results)),4) if results else None,
             'failed_by_kind':dict(sorted(Counter(x.get('kind','?') for x in results if case_failed(x)).items())),
             'agent_rate':round(agents/len(results),4) if results else None,'p50_ms':statistics.median(lat) if lat else None,'p95_ms':sorted(lat)[max(0,int(.95*len(lat))-1)] if lat else None,'results_file':str(out)}
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    report=OUTPUT/'report.md'
    previous=report.read_text(encoding='utf-8') if report.exists() else '# Admin E2E v1 — báo cáo\n\nDữ liệu kiểm thử là bộ mô phỏng, không phải số liệu cửa hàng thật.\n\n'
    block=(f"## Chạy live: {args.target}\n\n"
           f"- Số ca: {summary['cases']}\n- Đúng số chính: {summary['answer_number_accuracy']}\n- Đúng dữ liệu biểu đồ: {summary['chart_accuracy']}\n"
           f"- Đúng từ chối/thiếu dữ liệu: {summary['refusal_missing_data_accuracy']}\n- Fallback không phải agent: {summary['fallback_rate']}\n"
           f"- Độ trễ p50/p95: {summary['p50_ms']} / {summary['p95_ms']} ms\n- Số ca trượt theo loại: {summary['failed_by_kind'] or 'không'}\n- Kết quả từng ca: `{out.name}`\n\n")
    report.write_text(replace_report_block(previous,args.target,block),encoding='utf-8')

if __name__=='__main__':main()
