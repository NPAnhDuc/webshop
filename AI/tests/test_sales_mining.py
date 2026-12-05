from hashlib import sha256
from itertools import combinations
import sqlite3
import pytest
from shopbot.sales_mining import retained_orders,rfm_features,apriori,cluster_rfm


@pytest.fixture
def ledger(tmp_path):
    p=tmp_path/'source.sqlite'
    with sqlite3.connect(p) as c:
        c.executescript('''CREATE TABLE orders(id TEXT,day TEXT,customer_id TEXT);
        CREATE TABLE products(sku TEXT,category TEXT);
        CREATE TABLE order_items(id TEXT,order_id TEXT,sku TEXT,quantity INTEGER,revenue INTEGER);
        CREATE TABLE returns(item_id TEXT,day TEXT,quantity INTEGER,refund INTEGER);
        INSERT INTO products VALUES('a','laptop'),('b','mouse');
        INSERT INTO orders VALUES('o1','2026-01-01','c1'),('o2','2026-01-10','c1'),('o3','2026-01-20','c2');
        INSERT INTO order_items VALUES('i1','o1','a',2,200),('i2','o1','b',1,20),('i3','o2','a',1,100),('i4','o3','b',1,20);
        INSERT INTO returns VALUES('i1','2026-01-05',1,100),('i4','2026-01-25',1,20),('i3','2026-02-05',1,100);''')
    return p


def test_cutoff_return_and_order_grain(ledger):
    before=sha256(ledger.read_bytes()).hexdigest()
    orders=retained_orders(ledger,'2026-01-01','2026-02-01')
    assert sha256(ledger.read_bytes()).hexdigest()==before
    features=rfm_features(orders,'2026-02-01')
    assert features==[dict(recency_days=22,frequency_orders=2,monetary_vnd=220)]
    assert len(orders)==3 and orders[0]['skus']=={'a','b'}
    assert rfm_features(retained_orders(ledger,'2026-01-01','2026-02-10'),'2026-02-10')[0]['frequency_orders']==1


def test_return_exceeding_original_fails(ledger):
    with sqlite3.connect(ledger) as c:c.execute("INSERT INTO returns VALUES('i1','2026-01-26',9,900)")
    with pytest.raises(ValueError):retained_orders(ledger,'2026-01-01','2026-02-01')


def test_support_denominator_is_all_baskets_and_deduplicated():
    baskets=[['a','a','b'],['a','b'],['a'],['c']]
    result=apriori(baskets,min_support=.25,min_count=1,min_confidence=.1)
    rule=next(r for r in result['rules'] if r['antecedent']==['b'] and r['consequent']==['a'])
    assert rule['transactions']==4 and rule['cooccurrence_count']==2
    assert rule['support']==.5 and rule['confidence']==1 and rule['lift']==pytest.approx(4/3)


def test_apriori_matches_brute_force_for_three_items():
    baskets=[{'a','b','c'}]*5+[{'a'},{'b'},{'c'},{'d'}]
    result=apriori(baskets,min_support=.2,min_count=2,min_confidence=.1)
    for rule in result['rules']:
        left=set(rule['antecedent']);right=set(rule['consequent'])
        together=sum(left|right<=t for t in baskets)
        assert rule['cooccurrence_count']==together
        assert rule['confidence']==pytest.approx(together/sum(left<=t for t in baskets))
        assert rule['lift']==pytest.approx(rule['confidence']/(sum(right<=t for t in baskets)/len(baskets)))
    assert any(len(r['antecedent'])+len(r['consequent'])==3 for r in result['rules'])


def test_no_silent_threshold_relaxation():
    assert apriori([{'a','b'},{'a'},{'b'}],min_count=5)['rules']==[]


def test_clustering_aggregates_only_and_handles_small_sample():
    assert cluster_rfm([])['status']=='insufficient_customers'
    features=[dict(recency_days=i+1,frequency_orders=1+(i%4),monetary_vnd=1000*(i+1)) for i in range(12)]
    result=cluster_rfm(features,max_k=3)
    assert sum(c['customers'] for c in result['clusters'])==12
    assert result['selected_k'] in (2,3)
    assert all(set(c)=={'cluster','customers','median_recency_days','median_frequency_orders','median_monetary_vnd'} for c in result['clusters'])


@pytest.mark.parametrize('kwargs',[dict(min_support=0),dict(min_support=2),dict(min_count=0),dict(min_confidence=2),dict(max_size=4)])
def test_bad_thresholds_rejected(kwargs):
    with pytest.raises(ValueError):apriori([{'a'}],**kwargs)
