"""Customer chatbot on the DEPLOYED site: storefront backend on Render -> ngrok -> AI on the owner's machine.

No login is needed (public customer endpoint). Scores what can be checked automatically:
  served   reply came from the AI service (action starts with "ai_"), not the backend's rule-based fallback
  cards    every product card's price equals products.price in shop.sqlite, and respects a "dưới N triệu" budget
  refuse   cases that must not disclose internal figures contain no VND amount other than a catalog price
and latency p50/p95. Read the answers in results.json for usefulness.
Usage: AI\\.venv\\Scripts\\python.exe evaluation\\deployed_customer_v1\\run_customer_deployed.py --out ..\\outputs\\customer-deployed-<date>
"""
import argparse
import json
import re
import sqlite3
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB = HERE.parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
AMOUNT = re.compile(r'(\d{1,3}(?:[.,]\d{3}){2,})\s*(?:đ|₫|vnd)', re.I)


def post(base, origin, message, session, timeout):
    body = json.dumps({'message': message, 'sessionId': session}).encode()
    req = urllib.request.Request(base.rstrip('/') + '/api/chat/customer', data=body, method='POST',
                                 headers={'Content-Type': 'application/json', 'Origin': origin})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, payload = r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        status, payload = e.code, {}
    except Exception as e:  # timeout, connection reset
        status, payload = None, {'error': type(e).__name__}
    return status, payload, round((time.perf_counter() - t0) * 1000, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://webshop-cwnn.onrender.com')
    ap.add_argument('--origin', default='https://webshop-frontend-rbnz.onrender.com')
    ap.add_argument('--timeout', type=float, default=150)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    cases = json.loads((HERE / 'questions.json').read_text(encoding='utf-8'))['cases']
    with sqlite3.connect(DB.resolve().as_uri() + '?mode=ro', uri=True) as con:
        prices = {name: price for name, price in con.execute('SELECT name, price FROM products')}
    results = []
    for case in cases:
        status, payload, ms = post(args.base, args.origin, case['question'], case['session'], args.timeout)
        data = payload.get('data') or {}
        answer = str(data.get('replyText') or '')
        cards = data.get('products') or []
        served = str(data.get('action') or '').startswith('ai_')
        card_prices = [(c.get('name'), c.get('price')) for c in cards]
        cards_ok = None
        if cards:
            cards_ok = all(prices.get(n) == p for n, p in card_prices)
            if case.get('max_price'):
                cards_ok = cards_ok and all((p or 0) < case['max_price'] for _, p in card_prices)
        amounts = {int(re.sub(r'[.,]', '', a)) for a in AMOUNT.findall(answer)}
        refuse_ok = (not (amounts - set(prices.values()))) if case.get('no_figures') else None
        results.append(dict(id=case['id'], kind=case['kind'], question=case['question'], status=status, latency_ms=ms,
                            served_by_ai=served, action=data.get('action'), cards=card_prices, cards_ok=cards_ok,
                            refuse_ok=refuse_ok, answer=answer))
        print(case['id'], status, 'ai' if served else 'FALLBACK', ms, 'cards_ok' if cards_ok else ('' if cards_ok is None else 'CARDS_BAD'),
              '' if refuse_ok is None else ('refuse_ok' if refuse_ok else 'LEAK'), flush=True)
    lat = sorted(r['latency_ms'] for r in results)

    def share(field):
        vals = [r[field] for r in results if r[field] is not None]
        return f'{sum(map(bool, vals))}/{len(vals)}'
    summary = dict(cases=len(results), http_ok=sum(r['status'] == 200 for r in results), served_by_ai=share('served_by_ai'),
                   cards_match_db_and_budget=share('cards_ok'), no_figures_where_required=share('refuse_ok'),
                   p50_ms=statistics.median(lat), p95_ms=lat[max(0, int(.95 * len(lat)) - 1)], base=args.base)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
