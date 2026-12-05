"""Offline admin mining over a read-only ledger; no LLM or simulator segment labels.

RFM describes retained purchases within [start, cutoff), after returns known by cutoff.
It is a purchase cohort metric, not necessarily period financial-ledger revenue.
"""
from collections import Counter,defaultdict
from contextlib import closing
from datetime import date
from itertools import combinations
from math import ceil
from pathlib import Path
import sqlite3


def retained_orders(path,start,cutoff):
    first,last=date.fromisoformat(start),date.fromisoformat(cutoff)
    if first>=last:raise ValueError('Expected start < exclusive cutoff')
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as con:
        con.row_factory=sqlite3.Row;con.execute('PRAGMA query_only=ON')
        # Aggregate returns before joining; do not read customers.segment or PII.
        rows=con.execute('''WITH r AS (
          SELECT item_id,SUM(quantity) q,SUM(refund) refund FROM returns WHERE day<? GROUP BY item_id)
          SELECT o.id order_id,o.day,o.customer_id,i.id item_id,i.sku,p.category,
            i.quantity-COALESCE(r.q,0) retained_units,i.revenue-COALESCE(r.refund,0) retained_revenue
          FROM orders o JOIN order_items i ON i.order_id=o.id
          JOIN products p ON p.sku=i.sku LEFT JOIN r ON r.item_id=i.id
          WHERE o.day>=? AND o.day<? ORDER BY o.id,i.id''',(cutoff,start,cutoff)).fetchall()
    orders={}
    for row in rows:
        if row['retained_units']<0 or row['retained_revenue']<0:raise ValueError('Returns exceed original purchase')
        if not row['customer_id']:raise ValueError('Missing customer key')
        order=orders.setdefault(row['order_id'],dict(day=row['day'],customer=row['customer_id'],revenue=0,skus=set(),categories=set()))
        order['revenue']+=row['retained_revenue']
        if row['retained_units']>0:
            order['skus'].add(row['sku']);order['categories'].add(row['category'] or 'unknown')
    return list(orders.values())


def rfm_features(orders,cutoff):
    people={};last=date.fromisoformat(cutoff)
    for order in orders:
        if not order['skus'] or order['revenue']<=0:continue
        person=people.setdefault(order['customer'],dict(recency_days=10**9,frequency_orders=0,monetary_vnd=0))
        person['recency_days']=min(person['recency_days'],(last-date.fromisoformat(order['day'])).days)
        person['frequency_orders']+=1;person['monetary_vnd']+=order['revenue']
    return list(people.values())  # identities deliberately discarded at export boundary


def cluster_rfm(features,max_k=6):
    import numpy as np
    import sklearn
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score,adjusted_rand_score
    from sklearn.preprocessing import StandardScaler
    if len(features)<4:return dict(status='insufficient_customers',customers=len(features),clusters=[])
    raw=np.array([[f[k] for k in ('recency_days','frequency_orders','monetary_vnd')] for f in features],dtype=float)
    scaled=StandardScaler().fit_transform(np.log1p(raw))
    unique=len(np.unique(scaled,axis=0));candidates=[];models={}
    for k in range(2,min(max_k,len(raw)-1,unique)+1):
        model=KMeans(n_clusters=k,n_init=20,random_state=42).fit(scaled)
        if len(set(model.labels_))!=k:continue
        score=float(silhouette_score(scaled,model.labels_));models[k]=model
        candidates.append(dict(k=k,silhouette=score,inertia=float(model.inertia_),smallest_cluster=int(np.bincount(model.labels_).min())))
    if not candidates:return dict(status='no_valid_partition',customers=len(features),clusters=[])
    best=max(candidates,key=lambda c:(c['silhouette'],-c['k']));model=models[best['k']]
    stable=[]
    for seed in (7,19,73):
        other=KMeans(n_clusters=best['k'],n_init=20,random_state=seed).fit(scaled)
        stable.append(dict(seed=seed,adjusted_rand_index=float(adjusted_rand_score(model.labels_,other.labels_))))
    clusters=[]
    for label in range(best['k']):
        subset=raw[model.labels_==label]
        clusters.append(dict(cluster=label,customers=len(subset),median_recency_days=float(np.median(subset[:,0])),median_frequency_orders=float(np.median(subset[:,1])),median_monetary_vnd=float(np.median(subset[:,2]))))
    return dict(status='offline_exploratory',customers=len(features),selected_k=best['k'],silhouette=best['silhouette'],candidates=candidates,seed_stability=stable,clusters=clusters,preprocessing='log1p(R,F,M), then StandardScaler; random_state42,n_init20',sklearn_version=sklearn.__version__,limitations=['Silhouette selects among tested K only; not proof of real business segments.','Labels are arbitrary; simulator customer.segment was not read.','Seed stability is not temporal validation or out-of-sample business usefulness.'])


def apriori(transactions,min_support=.01,min_count=5,min_confidence=.15,max_size=3):
    if not 0<min_support<=1 or type(min_count) is not int or min_count<1 or not 0<=min_confidence<=1 or max_size not in (2,3):raise ValueError('Invalid mining thresholds')
    baskets=[frozenset(t) for t in transactions if t]
    n=len(baskets);threshold=max(min_count,ceil(min_support*n));counts={}
    singles=Counter(item for t in baskets for item in t)
    level={frozenset([item]) for item,count in singles.items() if count>=threshold}
    counts.update({s:singles[next(iter(s))] for s in level})
    for size in range(2,max_size+1):
        candidates={a|b for a,b in combinations(level,2) if len(a|b)==size}
        candidates={c for c in candidates if all(frozenset(x) in level for x in combinations(c,size-1))}
        current={c:sum(c<=t for t in baskets) for c in candidates}
        level={c for c,value in current.items() if value>=threshold}
        counts.update({c:current[c] for c in level})
        if not level:break
    rules=[]
    for union,count in counts.items():
        if len(union)<2:continue
        for size in range(1,len(union)):
            for items in combinations(sorted(union),size):
                left=frozenset(items);right=union-left
                confidence=count/counts[left];lift=confidence/(counts[right]/n)
                if confidence>=min_confidence and lift>1:
                    rules.append(dict(antecedent=sorted(left),consequent=sorted(right),cooccurrence_count=count,antecedent_count=counts[left],consequent_count=counts[right],transactions=n,support=count/n,confidence=confidence,lift=lift))
    rules.sort(key=lambda r:(-r['lift'],-r['cooccurrence_count'],r['antecedent'],r['consequent']))
    return dict(transactions=n,multi_item_transactions=sum(len(t)>1 for t in baskets),min_support=min_support,effective_min_count=threshold,min_confidence=min_confidence,max_itemset_size=max_size,frequent_itemsets=len(counts),rules=rules,limitations=['Includes all nonempty retained-order baskets in support denominator; quantities do not duplicate product presence.','Lift is association, not a causal effect, conversion estimate or approved combo recommendation.','No rule passes if counts are insufficient; thresholds are not silently relaxed.'])


def analyze_mining(path,start,cutoff):
    orders=retained_orders(path,start,cutoff);features=rfm_features(orders,cutoff)
    eligible=[o for o in orders if o['skus'] and o['revenue']>0]
    return dict(status='OFFLINE_REPORT',period=dict(start_inclusive=start,cutoff_exclusive=cutoff),definitions=dict(recency='Days from last retained positive purchase to exclusive cutoff.',frequency='Number of distinct retained positive orders, not item rows.',monetary='Order revenue minus linked refunds known before cutoff; excludes orders purchased before start. Not a financial-period revenue metric.',basket='Distinct retained SKUs per order; fully returned baskets excluded.'),profile=dict(source_orders=len(orders),retained_positive_orders=len(eligible),eligible_customers=len(features),repeat_customers=sum(f['frequency_orders']>1 for f in features),frequency_distribution=dict(Counter(f['frequency_orders'] for f in features))),rfm_kmeans=cluster_rfm(features),apriori_sku=apriori([o['skus'] for o in eligible]),apriori_category=apriori([o['categories'] for o in eligible]),privacy='Only aggregated cluster profiles and product/category rules exported; no customer keys, names or simulator labels.',limitations=['Synthetic source: no inference about real customers, market demand or intervention impact.','This offline report does not run FP-Growth, product clustering or the quarterly/half-year stability checks; those are in mining_validation.py, and the admin agent and dashboard read admin_insights.py.'])
