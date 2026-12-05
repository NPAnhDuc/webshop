"""Offline temporal validation and algorithm cross-checks for sales mining."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from typing import Iterable

from .sales_mining import apriori, cluster_rfm, retained_orders, rfm_features

ROOT=Path(__file__).resolve().parents[2]
DEFAULT_DB=ROOT/'AI/data/business_sql/scenario_v1/shop.sqlite'
MIN_SUPPORT=.01
MIN_COUNT=5
MIN_CONFIDENCE=.15
MAX_ITEMSET_SIZE=3
QUARTERS=[
    {'name':'Q4/2025','start':'2025-10-01','end':'2026-01-01'},
    {'name':'Q1/2026','start':'2026-01-01','end':'2026-04-01'},
    {'name':'Q2/2026','start':'2026-04-01','end':'2026-07-01'},
    {'name':'Q3/2026','start':'2026-07-01','end':'2026-10-01'},
]


def database_sha256(path: str|Path=DEFAULT_DB) -> str:
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()


def _connect(path):
    con=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA query_only=ON')
    return con


def baskets_for_period(path,start,end,dimension='category'):
    if dimension not in ('category','sku'):raise ValueError('dimension must be category or sku')
    orders=retained_orders(path,start,end)
    return [set(o['categories' if dimension=='category' else 'skus']) for o in orders if o['skus'] and o['revenue']>0]


def _itemset_counts(baskets,min_support=MIN_SUPPORT,min_count=MIN_COUNT,max_size=MAX_ITEMSET_SIZE):
    rows=[frozenset(t) for t in baskets if t]
    n=len(rows)
    if not n:return {},0
    cutoff=max(min_count,int(__import__('math').ceil(min_support*n)))
    counts=Counter()
    for basket in rows:
        for size in range(1,min(max_size,len(basket))+1):
            counts.update(frozenset(x) for x in combinations(sorted(basket),size))
    return {k:v for k,v in counts.items() if v>=cutoff},n


def _rules_from_counts(counts,n,min_confidence=MIN_CONFIDENCE):
    counts={frozenset(k):v for k,v in counts.items()}
    rules=[]
    if not n:return rules
    for union,count in counts.items():
        if len(union)<2:continue
        ordered=sorted(union)
        for size in range(1,len(union)):
            for parts in combinations(ordered,size):
                left=frozenset(parts);right=union-left
                left_count=counts.get(left,0);right_count=counts.get(right,0)
                if not left_count or not right_count:continue
                confidence=count/left_count; lift=confidence/(right_count/n)
                if confidence>=min_confidence and lift>1:
                    rules.append({'antecedent':sorted(left),'consequent':sorted(right),'cooccurrence_count':count,
                      'antecedent_count':left_count,'consequent_count':right_count,'transactions':n,
                      'support':count/n,'confidence':confidence,'lift':lift})
    rules.sort(key=lambda r:(-r['lift'],-r['cooccurrence_count'],r['antecedent'],r['consequent']))
    return rules


class _FPNode:
    __slots__=('item','count','parent','children','link')
    def __init__(self,item,parent=None):
        self.item=item;self.count=0;self.parent=parent;self.children={};self.link=None


def _build_fp_tree(weighted_baskets,minimum):
    frequencies=Counter()
    for basket,weight in weighted_baskets:
        for item in basket:frequencies[item]+=weight
    frequencies={i:n for i,n in frequencies.items() if n>=minimum}
    if not frequencies:return None,None
    header={item:{'count':count,'head':None,'tail':None} for item,count in frequencies.items()}
    root=_FPNode(None)
    order={item:rank for rank,item in enumerate(sorted(frequencies,key=lambda x:(-frequencies[x],str(x))))}
    for basket,weight in weighted_baskets:
        items=sorted((i for i in basket if i in frequencies),key=lambda i:order[i])
        node=root
        for item in items:
            child=node.children.get(item)
            if child is None:
                child=_FPNode(item,node);node.children[item]=child
                link=header[item]
                if link['head'] is None:link['head']=child
                else:link['tail'].link=child
                link['tail']=child
            child.count+=weight;node=child
    return root,header


def fp_growth(transactions,min_support=MIN_SUPPORT,min_count=MIN_COUNT,max_size=MAX_ITEMSET_SIZE):
    """Return exact frequent-itemset counts mined by a compact conditional FP-tree."""
    if not 0<min_support<=1 or min_count<1 or max_size<1:raise ValueError('invalid FP-Growth thresholds')
    baskets=[frozenset(t) for t in transactions if t]
    n=len(baskets)
    if not n:return {'transactions':0,'effective_min_count':min_count,'itemsets':{}}
    from math import ceil
    threshold=max(min_count,ceil(min_support*n))
    root,header=_build_fp_tree([(b,1) for b in baskets],threshold)
    found={}
    def mine(tree,table,prefix):
        if tree is None:return
        # Least-frequent suffix first is the canonical FP-Growth mining order.
        for item in sorted(table,key=lambda x:(table[x]['count'],str(x))):
            grown=prefix|frozenset((item,))
            if len(grown)>max_size:continue
            found[grown]=table[item]['count']
            if len(grown)>=max_size:continue
            base=[];node=table[item]['head']
            while node is not None:
                path=[];parent=node.parent
                while parent is not None and parent.item is not None:
                    path.append(parent.item);parent=parent.parent
                if path:base.append((frozenset(path),node.count))
                node=node.link
            conditional,conditional_header=_build_fp_tree(base,threshold)
            mine(conditional,conditional_header,grown)
    mine(root,header,frozenset())
    return {'transactions':n,'effective_min_count':threshold,
            'itemsets':{tuple(sorted(k)):v for k,v in sorted(found.items(),key=lambda x:(len(x[0]),tuple(sorted(x[0]))))}}


def compare_fp_growth(transactions,dimension):
    t0=time.perf_counter();ap=apriori(transactions,MIN_SUPPORT,MIN_COUNT,MIN_CONFIDENCE,MAX_ITEMSET_SIZE);ap_seconds=time.perf_counter()-t0
    t0=time.perf_counter();fp=fp_growth(transactions,MIN_SUPPORT,MIN_COUNT,MAX_ITEMSET_SIZE);fp_seconds=time.perf_counter()-t0
    exact_counts=_itemset_counts(transactions,MIN_SUPPORT,MIN_COUNT,MAX_ITEMSET_SIZE)[0]
    fp_items={tuple(k):v for k,v in fp['itemsets'].items()}
    itemsets_equal=fp_items=={tuple(sorted(k)):v for k,v in exact_counts.items()}
    rule_counts=len(_rules_from_counts(fp_items,fp['transactions']))
    # sales_mining.apriori does not expose singleton/itemset count maps; verify its
    # total count and every emitted association rule against FP-Growth's counts.
    fp_rules=_rules_from_counts(fp_items,fp['transactions'])
    def signature(rule):
        return (tuple(rule['antecedent']),tuple(rule['consequent']),rule.get('cooccurrence_count'),
                rule.get('antecedent_count'),rule.get('consequent_count'),rule.get('transactions'),
                round(rule['support'],12),round(rule['confidence'],12),round(rule['lift'],12))
    rules_equal=sorted(map(signature,ap['rules']))==sorted(map(signature,fp_rules))
    totals_equal=len(fp_items)==ap['frequent_itemsets']
    return {'dimension':dimension,'transactions':ap['transactions'],'thresholds':{'min_support':MIN_SUPPORT,'min_count':MIN_COUNT,'min_confidence':MIN_CONFIDENCE,'max_itemset_size':MAX_ITEMSET_SIZE},
      'apriori':{'frequent_itemset_count':ap['frequent_itemsets'],'rule_count':len(ap['rules']),'seconds':ap_seconds},
      'fp_growth':{'frequent_itemset_count':len(fp_items),'rule_count':rule_counts,'seconds':fp_seconds},
      'itemset_counts_equal_to_exhaustive_reference':itemsets_equal,'itemset_total_matches_apriori':totals_equal,
      'association_rules_match_apriori':rules_equal,'all_checks_pass':itemsets_equal and totals_equal and rules_equal}


def _rule_metrics(baskets,antecedent,consequent):
    sets=[set(x) for x in baskets if x];n=len(sets)
    if not n:return {'transactions':0,'union_count':0,'support':None,'confidence':None,'lift':None,'enough_data':False,'qualifies':False}
    left=set(antecedent);right=set(consequent)
    left_n=sum(left<=x for x in sets);right_n=sum(right<=x for x in sets);both=sum((left|right)<=x for x in sets)
    support=both/n;confidence=both/left_n if left_n else None;lift=confidence/(right_n/n) if confidence is not None and right_n else None
    required=max(MIN_COUNT,__import__('math').ceil(MIN_SUPPORT*n))
    enough=n>=MIN_COUNT and left_n>0 and right_n>0
    qualifies=bool(enough and both>=required and support>=MIN_SUPPORT and confidence is not None and confidence>=MIN_CONFIDENCE and lift is not None and lift>1)
    return {'transactions':n,'union_count':both,'antecedent_count':left_n,'consequent_count':right_n,
       'support':support,'confidence':confidence,'lift':lift,'enough_data':enough,'qualifies':qualifies}


def temporal_basket_stability(path=DEFAULT_DB):
    full=baskets_for_period(path,'2025-10-01','2026-10-01','category')
    annual=apriori(full,MIN_SUPPORT,MIN_COUNT,MIN_CONFIDENCE,MAX_ITEMSET_SIZE)
    quarters={q['name']:baskets_for_period(path,q['start'],q['end'],'category') for q in QUARTERS}
    laws=[]
    for rule in annual['rules']:
        per={name:_rule_metrics(baskets,rule['antecedent'],rule['consequent']) for name,baskets in quarters.items()}
        qualifying=sum(x['qualifies'] for x in per.values())
        adequate=[x for x in per.values() if x['enough_data']]
        stable=qualifying>=3 and bool(adequate) and all(x['lift'] is not None and x['lift']>1 for x in adequate)
        laws.append({'antecedent':rule['antecedent'],'consequent':rule['consequent'],'annual':{k:rule[k] for k in ('cooccurrence_count','support','confidence','lift','transactions')},'quarters':per,'qualifying_quarters':qualifying,'stable':stable})
    return {'annual_transactions':annual['transactions'],'annual_rule_count':len(laws),'stable_rule_count':sum(r['stable'] for r in laws),
      'thresholds':{'min_support':MIN_SUPPORT,'min_count':MIN_COUNT,'min_confidence':MIN_CONFIDENCE,'max_itemset_size':MAX_ITEMSET_SIZE},'rules':laws}


def basket_train_test(path=DEFAULT_DB):
    train=baskets_for_period(path,'2025-10-01','2026-07-01','category')
    test=baskets_for_period(path,'2026-07-01','2026-10-01','category')
    trained=apriori(train,MIN_SUPPORT,MIN_COUNT,MIN_CONFIDENCE,MAX_ITEMSET_SIZE)
    rows=[]
    for rule in trained['rules']:
        result=_rule_metrics(test,rule['antecedent'],rule['consequent'])
        rows.append({'antecedent':rule['antecedent'],'consequent':rule['consequent'],
          'train':{k:rule[k] for k in ('cooccurrence_count','support','confidence','lift','transactions')},'test':result,
          'retained':bool(result['qualifies'])})
    return {'train_period':['2025-10-01','2026-07-01'],'test_period':['2026-07-01','2026-10-01'],
      'train_transactions':len(train),'test_transactions':len(test),'train_rule_count':len(rows),
      'retained_count':sum(r['retained'] for r in rows),'rules':rows,
      'retained_definition':'In Q3: union count >= max(5, ceil(1% of test transactions)), support >= 1%, confidence >= 0.15 and lift > 1.'}


def _keyed_rfm(orders,cutoff):
    last=date.fromisoformat(cutoff);people={}
    for order in orders:
        if not order['skus'] or order['revenue']<=0:continue
        p=people.setdefault(order['customer'],{'recency_days':10**9,'frequency_orders':0,'monetary_vnd':0})
        p['recency_days']=min(p['recency_days'],(last-date.fromisoformat(order['day'])).days)
        p['frequency_orders']+=1;p['monetary_vnd']+=order['revenue']
    return people


def _rfm_labels(features_by_id,selected_k):
    if not selected_k or not isinstance(selected_k,int):return None
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler
    # Preserve retained_orders()/rfm_features() insertion order so random_state=42
    # reproduces cluster_rfm's fit order; common IDs are aligned only for ARI.
    ids=list(features_by_id)
    raw=np.asarray([[features_by_id[i][k] for k in ('recency_days','frequency_orders','monetary_vnd')] for i in ids],dtype=float)
    scaled=StandardScaler().fit_transform(np.log1p(raw))
    labels=KMeans(n_clusters=selected_k,n_init=20,random_state=42).fit_predict(scaled)
    return dict(zip(ids,map(int,labels)))


def rfm_temporal_stability(path=DEFAULT_DB):
    windows=[{'name':'2025-10_to_2026-03','start':'2025-10-01','end':'2026-04-01'},
             {'name':'2026-04_to_2026-09','start':'2026-04-01','end':'2026-10-01'}]
    summaries={};feature_maps={}
    for w in windows:
        orders=retained_orders(path,w['start'],w['end']); keyed=_keyed_rfm(orders,w['end']);feature_maps[w['name']]=keyed
        public=rfm_features(orders,w['end']);summary=cluster_rfm(public)
        summaries[w['name']]={'period':[w['start'],w['end']],'customers':len(public),
           'selected_k':summary.get('selected_k'),'silhouette':summary.get('silhouette'),
           'clusters':summary.get('clusters',[]),'seed_stability':summary.get('seed_stability',[]),
           'status':summary.get('status')}
    names=[w['name'] for w in windows];common=sorted(set(feature_maps[names[0]])&set(feature_maps[names[1]]))
    labels_a=_rfm_labels(feature_maps[names[0]],summaries[names[0]]['selected_k'])
    labels_b=_rfm_labels(feature_maps[names[1]],summaries[names[1]]['selected_k'])
    ari=None
    if len(common)>=2 and labels_a is not None and labels_b is not None:
        from sklearn.metrics import adjusted_rand_score
        ari=float(adjusted_rand_score([labels_a[i] for i in common],[labels_b[i] for i in common]))
    same_k=summaries[names[0]]['selected_k']==summaries[names[1]]['selected_k']
    stable=bool(ari is not None and ari>=.75 and same_k)
    return {'windows':summaries,'common_customer_count':len(common),'adjusted_rand_index':ari,'same_selected_k':same_k,
      'stability_thresholds':{'ari_at_least':.75,'selected_k_must_match':True},
      'conclusion':'stable' if stable else 'not_stable','silhouette_absolute_difference':abs(summaries[names[0]]['silhouette']-summaries[names[1]]['silhouette']) if summaries[names[0]]['silhouette'] is not None and summaries[names[1]]['silhouette'] is not None else None,
      'privacy':'Customer identifiers are used only in memory for the overlap/ARI calculation and are never returned.'}


def product_feature_rows(path=DEFAULT_DB):
    with closing(_connect(path)) as con:
        rows=con.execute('''WITH ledger AS (
          SELECT sku,SUM(revenue) net_revenue,SUM(quantity) net_units,SUM(cost) net_cost,
            SUM(CASE WHEN kind='sale' THEN quantity ELSE 0 END) sold_units,
            COUNT(DISTINCT CASE WHEN kind='sale' AND quantity>0 THEN day END) selling_days
          FROM financial_ledger WHERE day>='2025-10-01' AND day<'2026-10-01' GROUP BY sku),
        returned AS (SELECT sku,SUM(quantity) returned_units FROM returns WHERE day>='2025-10-01' AND day<'2026-10-01' GROUP BY sku),
        stock_end AS (SELECT i.sku,i.quantity FROM inventory_daily i JOIN
          (SELECT sku,MAX(day) day FROM inventory_daily WHERE day<'2026-10-01' GROUP BY sku) m ON m.sku=i.sku AND m.day=i.day),
        stock_days AS (SELECT sku,SUM(CASE WHEN quantity>0 THEN 1 ELSE 0 END) days_in_stock
          FROM inventory_daily WHERE day>='2025-10-01' AND day<'2026-10-01' GROUP BY sku)
        SELECT p.sku,p.name,COALESCE(l.net_revenue,0) net_revenue,COALESCE(l.net_units,0) net_units,
          COALESCE(l.net_cost,0) net_cost,COALESCE(l.sold_units,0) sold_units,COALESCE(r.returned_units,0) returned_units,
          COALESCE(l.selling_days,0) selling_days,COALESCE(se.quantity,0) ending_inventory,COALESCE(sd.days_in_stock,0) days_in_stock
        FROM products p LEFT JOIN ledger l USING(sku) LEFT JOIN returned r USING(sku)
        LEFT JOIN stock_end se USING(sku) LEFT JOIN stock_days sd USING(sku) ORDER BY p.sku''').fetchall()
    output=[]
    for r in rows:
        revenue=float(r['net_revenue']);gross_profit=revenue-float(r['net_cost'])
        output.append({'sku':r['sku'],'name':r['name'],'net_revenue':revenue,'net_units':int(r['net_units']),
          'gross_margin_pct':gross_profit/revenue if revenue else 0.0,
          'return_rate':float(r['returned_units'])/float(r['sold_units']) if r['sold_units'] else 0.0,
          'selling_days':int(r['selling_days']),'ending_inventory':int(r['ending_inventory']),
          'days_in_stock':int(r['days_in_stock'])})
    return output


def product_clusters(path=DEFAULT_DB,max_k=6):
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score,silhouette_score
    from sklearn.preprocessing import StandardScaler
    rows=product_feature_rows(path)
    fields=('net_revenue','net_units','gross_margin_pct','return_rate','selling_days','ending_inventory','days_in_stock')
    if len(rows)<4:return {'status':'insufficient_products','products':len(rows),'clusters':[]}
    raw=np.asarray([[r[f] for f in fields] for r in rows],dtype=float)
    if not np.isfinite(raw).all():raise ValueError('Product feature matrix contains non-finite values')
    non_revenue_reference=StandardScaler().fit_transform(raw)[:,1:]

    def separation_score(labels):
        overall=non_revenue_reference.mean(axis=0)
        total=float(((non_revenue_reference-overall)**2).sum())
        between=0.0
        for label in np.unique(labels):
            subset=non_revenue_reference[labels==label]
            between+=len(subset)*float(((subset.mean(axis=0)-overall)**2).sum())
        return between/total if total else 0.0

    def fit_variant(name,matrix,preprocessing):
        scaled=StandardScaler().fit_transform(matrix)
        unique=len(np.unique(scaled,axis=0));candidates=[];models={}
        for k in range(2,min(max_k,len(rows)-1,unique)+1):
            model=KMeans(n_clusters=k,n_init=20,random_state=42).fit(scaled)
            if len(set(model.labels_))!=k:continue
            score=float(silhouette_score(scaled,model.labels_));models[k]=model
            candidates.append({'k':k,'silhouette':score,'inertia':float(model.inertia_),
              'smallest_cluster':int(np.bincount(model.labels_).min())})
        if not candidates:return {'status':'no_valid_partition','products':len(rows),'clusters':[],
          'features':list(fields),'preprocessing':preprocessing,'non_revenue_separation_score':None}
        best=max(candidates,key=lambda c:(c['silhouette'],-c['k']));selected=best['k'];labels=models[selected].labels_;stability=[]
        for seed in (7,19,73):
            other=KMeans(n_clusters=selected,n_init=20,random_state=seed).fit(scaled)
            stability.append({'seed':seed,'adjusted_rand_index':float(adjusted_rand_score(labels,other.labels_))})
        clusters=[]
        for label in range(selected):
            indexes=np.where(labels==label)[0];subset=raw[indexes]
            clusters.append({'cluster':label,'product_count':len(indexes),
              'skus':[{'sku':rows[i]['sku'],'name':rows[i]['name']} for i in indexes],
              'median_features':{f:float(np.median(subset[:,j])) for j,f in enumerate(fields)}})
        return {'status':'offline_exploratory','products':len(rows),'selected_k':selected,
          'silhouette':best['silhouette'],'candidates':candidates,'seed_stability':stability,
          'features':list(fields),'preprocessing':preprocessing,'non_revenue_separation_score':separation_score(labels),
          'clusters':clusters}

    raw_result=fit_variant('raw',raw,'StandardScaler on all raw features; KMeans n_init=20, random_state=42; seed checks 7, 19, 73.')
    transformed=raw.copy()
    log_indexes=[fields.index(x) for x in ('net_revenue','net_units','ending_inventory')]
    if np.any(transformed[:,log_indexes]<0):
        log_result={'status':'not_applicable_negative_input','products':len(rows),'clusters':[],
          'features':list(fields),'transformed_features':['net_revenue','net_units','ending_inventory'],
          'reason':'log1p không áp dụng được vì có giá trị nhỏ hơn 0; không tự dịch chuyển dữ liệu.'}
    else:
        transformed[:,log_indexes]=np.log1p(transformed[:,log_indexes])
        log_result=fit_variant('log1p',transformed,
          'log1p(net_revenue, net_units, ending_inventory), then StandardScaler; KMeans n_init=20, random_state=42; seed checks 7, 19, 73.')
        log_result['transformed_features']=['net_revenue','net_units','ending_inventory']
    raw_score=raw_result.get('non_revenue_separation_score');log_score=log_result.get('non_revenue_separation_score')
    if raw_score is None or log_score is None:better='not_comparable'
    elif abs(raw_score-log_score)<1e-9:better='tie'
    else:better='log1p' if log_score>raw_score else 'raw'
    explanation={'raw':'Biến thể raw phân tách rõ hơn theo sáu đặc trưng không phải doanh thu sau khi đối chiếu trong cùng không gian chuẩn hóa.',
      'log1p':'Biến thể log1p phân tách rõ hơn theo sáu đặc trưng không phải doanh thu sau khi đối chiếu trong cùng không gian chuẩn hóa.',
      'tie':'Hai biến thể có mức phân tách ngoài trục doanh thu gần như bằng nhau.',
      'not_comparable':'Không đủ kết quả để so mức phân tách ngoài trục doanh thu.'}[better]
    return {'status':'offline_exploratory','products':len(rows),'features':list(fields),
      'variants':{'raw':raw_result,'log1p':log_result},
      # Keep previous top-level raw fields so existing report consumers remain compatible.
      'selected_k':raw_result.get('selected_k'),'silhouette':raw_result.get('silhouette'),
      'candidates':raw_result.get('candidates',[]),'seed_stability':raw_result.get('seed_stability',[]),
      'preprocessing':raw_result['preprocessing'],'clusters':raw_result.get('clusters',[]),
      'comparison':{'non_revenue_feature_indices':[1,2,3,4,5,6],
        'metric':'BSS/TSS of six StandardScaler features excluding net_revenue; both labelings scored in the same raw-feature space.',
        'raw_non_revenue_separation_score':raw_score,'log1p_non_revenue_separation_score':log_score,
        'better_separation_beyond_revenue_axis':better,'interpretation':explanation},
      'limitations':['Data is simulated. Product clusters describe this scenario only; they are not reorder or purchasing recommendations.','Silhouette selection is exploratory and has no out-of-sample validation.','The non-revenue separation score is descriptive, not proof of useful product segments.']}


def run_validation(path=DEFAULT_DB):
    before=database_sha256(path)
    annual=baskets_for_period(path,'2025-10-01','2026-10-01','category')
    fp={'category':compare_fp_growth(annual,'category')}
    sku_baskets=baskets_for_period(path,'2025-10-01','2026-10-01','sku')
    fp['sku']=compare_fp_growth(sku_baskets,'sku')
    results={'database':str(Path(path).resolve().relative_to(ROOT)).replace('\\','/'),
      'database_sha256_before':before,'database_sha256_after':None,
      'thresholds':{'min_support':MIN_SUPPORT,'min_count':MIN_COUNT,'min_confidence':MIN_CONFIDENCE,'max_itemset_size':MAX_ITEMSET_SIZE},
      'basket_stability':temporal_basket_stability(path),'basket_train_test':basket_train_test(path),
      'rfm_temporal_stability':rfm_temporal_stability(path),'fp_growth_comparison':fp,
      'product_clustering':product_clusters(path),'synthetic_data_warning':'Scenario mô phỏng; không phải dữ liệu bán hàng thật.'}
    after=database_sha256(path);results['database_sha256_after']=after;results['database_unchanged']=before==after
    if before!=after:raise RuntimeError('Database hash changed during read-only validation')
    return results
