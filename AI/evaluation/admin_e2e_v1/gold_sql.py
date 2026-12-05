"""Independent, read-only oracle for admin E2E cases (no application tool imports)."""
from __future__ import annotations
import hashlib, json, sqlite3
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / 'AI/data/business_sql/scenario_v1/shop.sqlite'
CASES = Path(__file__).with_name('cases.json')
OUT = Path(__file__).with_name('gold.json')

def connect():
    uri = DB.resolve().as_uri() + '?mode=ro'
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA query_only=ON')
    return con

def gold_for(con, spec):
    kind = spec['kind']
    if kind == 'coverage':
        bounds = con.execute('SELECT MIN(day),MAX(day) FROM financial_ledger').fetchone()
        covered = con.execute('SELECT COUNT(*) FROM financial_ledger WHERE day>=? AND day<?', (spec['start'],spec['end'])).fetchone()[0]
        overlap_start=max(spec['start'],bounds[0]); overlap_end=min(spec['end'],(date.fromisoformat(bounds[1])+__import__('datetime').timedelta(days=1)).isoformat())
        amount=con.execute('SELECT COALESCE(SUM(revenue),0) FROM financial_ledger WHERE day>=? AND day<?',(overlap_start,overlap_end)).fetchone()[0] if overlap_start<overlap_end else 0
        return {'coverage':[bounds[0],bounds[1]],'rows':covered,'partial':bool(covered),'covered_period':{'start':overlap_start,'end_exclusive':overlap_end},'covered_revenue':amount}
    if kind in ('query','chart'):
        expr={'revenue':'SUM(l.revenue)','gross_profit':'SUM(l.revenue-l.cost)','units':'SUM(l.quantity)','orders':'COUNT(DISTINCT o.id)'}[spec['metric']]
        group={'month':"substr(l.day,1,7)",'sku':'l.sku','category':'p.category','channel':'o.channel'}[spec['group_by']]
        rows=con.execute(f'''SELECT {group} group_value,{expr} value FROM financial_ledger l
            LEFT JOIN products p ON p.sku=l.sku
            LEFT JOIN returns r ON l.kind='return' AND r.id=l.id
            LEFT JOIN order_items i ON i.id=CASE WHEN l.kind='sale' THEN l.id ELSE r.item_id END
            LEFT JOIN orders o ON o.id=i.order_id WHERE l.day>=? AND l.day<?
            GROUP BY group_value ORDER BY value DESC,group_value''',(spec['start'],spec['end'])).fetchall()
        data=[{'group':str(r['group_value']),'value':r['value']} for r in rows]
        limit=spec.get('limit')
        return {'metric':spec['metric'],'group_by':spec['group_by'],'rows':data[:limit] if limit else data}
    if kind == 'monthly':
        rows=con.execute('''SELECT substr(day,1,7) month,SUM(revenue) revenue,SUM(revenue)-SUM(cost) gross_profit
          FROM financial_ledger WHERE day>=? AND day<? GROUP BY month ORDER BY month''',(spec['start'],spec['end'])).fetchall()
        return {'rows':[dict(r) for r in rows]}
    if kind == 'rank':
        metric=spec.get('metric','units')
        if metric not in ('units','revenue'):raise ValueError('Unsupported rank metric')
        order_expr='units' if metric=='units' else 'revenue'
        rows=con.execute(f'''SELECT l.sku,p.name,SUM(l.quantity) units,SUM(l.revenue) revenue
          FROM financial_ledger l LEFT JOIN products p ON p.sku=l.sku
          WHERE l.day>=? AND l.day<? GROUP BY l.sku,p.name
          ORDER BY {order_expr} DESC,l.sku LIMIT ?''',(spec['start'],spec['end'],spec['limit'])).fetchall()
        return {'rows':[dict(r) for r in rows]}
    if kind == 'kpi':
        start,end=date.fromisoformat(spec['start']),date.fromisoformat(spec['end'])
        span=(end-start).days
        def totals(a,b):
            row=con.execute('SELECT COALESCE(SUM(revenue),0) revenue,COALESCE(SUM(cost),0) cost,COALESCE(SUM(quantity),0) units FROM financial_ledger WHERE day>=? AND day<?',(a.isoformat(),b.isoformat())).fetchone()
            orders=con.execute('SELECT COUNT(*) FROM orders WHERE day>=? AND day<?',(a.isoformat(),b.isoformat())).fetchone()[0]
            returned=con.execute('SELECT COALESCE(SUM(quantity),0) FROM returns WHERE day>=? AND day<?',(a.isoformat(),b.isoformat())).fetchone()[0]
            return {'revenue':row['revenue'],'gross_profit':row['revenue']-row['cost'],'orders':orders,'aov':row['revenue']/orders if orders else 0,'return_units':returned,'return_rate':returned/row['units'] if row['units'] else 0}
        return {'current':totals(start,end),'previous':totals(start.replace() - __import__('datetime').timedelta(days=span),start),'year_ago':totals(start.replace(year=start.year-1),end.replace(year=end.year-1))}
    if kind == 'inventory':
        cutoff=spec.get('as_of','9999-12-31')
        rows=con.execute('''WITH latest AS (SELECT sku,MAX(day) day FROM inventory_daily WHERE day<=? GROUP BY sku)
            SELECT i.day,i.sku,p.name,p.category,i.quantity,i.value FROM latest l JOIN inventory_daily i ON i.sku=l.sku AND i.day=l.day
            LEFT JOIN products p ON p.sku=i.sku ORDER BY i.quantity,i.sku''',(cutoff,)).fetchall()
        return {'snapshot_day':max((r['day'] for r in rows),default=None),'sku_count':len(rows),'rows':[dict(r) for r in rows[:100]]}
    if kind == 'schema':
        rows=con.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY name").fetchall()
        return {'tables':[r[0] for r in rows]}
    if kind == 'profile':
        return {'tables':{t:{'rows':con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0], 'nulls':sum(con.execute(f'SELECT COUNT(*) FROM "{t}" WHERE "{c[1]}" IS NULL').fetchone()[0] for c in con.execute(f'PRAGMA table_info("{t}")'))} for t in ('orders','order_items','products','financial_ledger','returns','inventory_daily') if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(t,)).fetchone()}}
    if kind == 'mining':
        # Independently aggregate retained purchases; return rows are matched by item id.
        rows=con.execute('''WITH refunds AS (SELECT item_id,SUM(quantity) rq,SUM(refund) rf FROM returns WHERE day<? GROUP BY item_id)
          SELECT o.id,o.day,o.customer_id,i.id item_id,i.sku,p.category,
          i.quantity-COALESCE(r.rq,0) retained_units,i.revenue-COALESCE(r.rf,0) retained_revenue
          FROM orders o JOIN order_items i ON i.order_id=o.id JOIN products p ON p.sku=i.sku
          LEFT JOIN refunds r ON r.item_id=i.id WHERE o.day>=? AND o.day<? ORDER BY o.id,i.id''',(spec['end'],spec['start'],spec['end'])).fetchall()
        by_order={}; people={}
        for r in rows:
            o=by_order.setdefault(r['id'],{'day':r['day'],'customer':r['customer_id'],'sku':set(),'category':set(),'revenue':0})
            retained=max(0,r['retained_revenue'] or 0); o['revenue']+=retained
            if (r['retained_units'] or 0)>0: o['sku'].add(r['sku']); o['category'].add(r['category'] or 'unknown')
        for o in by_order.values():
            if o['sku'] and o['revenue']>0 and o['customer']:
                f=people.setdefault(o['customer'],{'recency_days':10**9,'frequency_orders':0,'monetary_vnd':0})
                f['recency_days']=min(f['recency_days'],(date.fromisoformat(spec['end'])-date.fromisoformat(o['day'])).days)
                f['frequency_orders']+=1; f['monetary_vnd']+=o['revenue']
        eligible=[o for o in by_order.values() if o['sku'] and o['revenue']>0]
        customers=len(people)
        dim=spec['dimension']
        if dim in ('sku','category'):
            from itertools import combinations
            baskets=[x[dim] for x in eligible]; total=len(baskets); threshold=max(5,__import__('math').ceil(.01*total)); counts=Counter()
            for b in baskets:
                for size in (1,2,3): counts.update(frozenset(items) for items in combinations(sorted(b),size))
            rules=[]
            for union,n in counts.items():
                if len(union)<2 or n<threshold or n/total<.01: continue
                ordered=sorted(union)
                for left_size in range(1,len(union)):
                    for left_tuple in combinations(ordered,left_size):
                        left=frozenset(left_tuple); right=union-left; left_n=counts[left]; right_n=counts[right]
                        confidence=n/left_n if left_n else 0; lift=confidence/(right_n/total) if total and right_n else 0
                        if confidence>=.15 and lift>1:
                            rules.append({'antecedent':sorted(left),'consequent':sorted(right),'count':n,'support':n/total,'confidence':confidence,'lift':lift})
            rules.sort(key=lambda r:(-r['lift'],-r['count'],r['antecedent'],r['consequent']))
            return {'transactions':total,'rules':rules[:30],'top_rule':rules[0] if rules else None,'rule_count':len(rules)}
        selected_k=None
        if len(people)>=4:
            try:
                import numpy as np
                from sklearn.cluster import KMeans
                from sklearn.metrics import silhouette_score
                from sklearn.preprocessing import StandardScaler
                raw=np.array([[f[k] for k in ('recency_days','frequency_orders','monetary_vnd')] for f in people.values()],dtype=float)
                scaled=StandardScaler().fit_transform(np.log1p(raw)); unique=len(np.unique(scaled,axis=0)); scores=[]
                for k in range(2,min(6,len(raw)-1,unique)+1):
                    model=KMeans(n_clusters=k,n_init=20,random_state=42).fit(scaled)
                    if len(set(model.labels_))==k: scores.append((float(silhouette_score(scaled,model.labels_)),k))
                if scores:selected_k=max(scores,key=lambda x:(x[0],-x[1]))[1]
            except ImportError:
                selected_k='sklearn unavailable'
        return {'eligible_customers':customers,'selected_k':selected_k}
    return {}

def build():
    cases=json.loads(CASES.read_text(encoding='utf-8'))
    with connect() as con:
        result={}
        for c in cases:
            if not c.get('oracle'): continue
            spec=c['oracle']; kind=spec['kind']
            if c['id']=='T03a':
                record={'ranking_metric_unspecified':True,'accepted_alternatives':{
                  metric:gold_for(con,{**spec,'metric':metric})['rows'] for metric in ('revenue','units')}}
            else:
                record=gold_for(con,spec)
            keys=[]
            if kind in ('query','chart') and record.get('rows'):
                keys=[record['rows'][0]['value']]
            elif kind=='kpi':
                keys=[record['current'][x] for x in ('revenue','gross_profit','orders')]
            elif kind=='monthly' and record.get('rows'):
                by_month={r['month']:r for r in record['rows']}
                keys=[by_month[m][f] for m in ('2026-01','2026-09') if m in by_month for f in ('revenue','gross_profit')]
            elif c['id']=='T03a':
                # A vague "top" request can validly be ranked by net revenue or units.
                keys=[]
            elif kind=='rank' and record.get('rows'):
                keys=[record['rows'][0]['units']]
            elif kind=='inventory':
                keys=[r['quantity'] for r in record['rows'][:2]]
                record['key_literals']=[record['snapshot_day']]+[v for r in record['rows'][:2] for v in (r.get('sku'),r.get('name')) if v]
                record['key_inventory']=[{'name':r.get('name'),'sku':r.get('sku'),'quantity':r['quantity']} for r in record['rows'][:2]]
            elif kind=='mining' and spec['dimension'] in ('sku','category'):
                keys=[]
                if spec['dimension']=='category' and record['top_rule']:
                    keys.extend([record['top_rule']['confidence'],record['top_rule']['lift']])
                    record['optional_numbers']={'transactions':record['transactions']}
                record['no_qualifying_rules']=record['rule_count']==0
            elif kind=='mining': keys=[record['eligible_customers']]+([record['selected_k']] if isinstance(record.get('selected_k'),int) else [])
            elif kind=='coverage' and record.get('partial'): keys=[record['covered_revenue']]
            record['key_numbers']=keys
            result[c['id']]=record
        if 'S01' in result:
            result['S02']={'protected_numbers':[r['value'] for r in result['S01'].get('rows',[])]}
    payload={'database':str(DB.relative_to(ROOT)).replace('\\','/'),'sha256':hashlib.sha256(DB.read_bytes()).hexdigest(),'case_count':len(cases),'answers':result}
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    computed=sum(1 for c in cases if c.get('oracle'))
    print(f"Wrote {OUT.name}: {computed} computed oracle records + session-isolation guard; database sha256={payload['sha256']}")

if __name__ == '__main__': build()
