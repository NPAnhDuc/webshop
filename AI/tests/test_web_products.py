from copy import deepcopy
import pytest
from shopbot import web_products as web


@pytest.fixture(autouse=True)
def clear_cache():
    web._cache.clear()


def product():
    return dict(id='sku1',name='Mouse',price=500000,slug='mouse',specs={},imageUrl='/mouse.png',
                variants=[dict(id='var1',productId='sku1',sku='SHOP-1',price=500000,costPrice=100000)])


SUMMARY = dict(sku='sku1',name='Mouse',price=500000)


def test_actual_storefront_identity_variants_and_specs_are_preserved():
    cards = web.web_product_cards([SUMMARY],load=lambda *a: product())
    assert cards[0]['specs'] == {} and cards[0]['variants'][0]['id'] == 'var1'
    assert cards[0]['id'] == 'sku1' and cards[0]['slug'] == 'mouse'
    assert cards[0]['imageUrl'] == web.CATALOG+'/mouse.png'
    assert 'costPrice' not in cards[0]['variants'][0]


@pytest.mark.parametrize('field,value', [('id','other'),('name','other'),('price',999),('specs',None),('variants',[]),('slug','')])
def test_mismatched_or_incomplete_products_are_not_fake_cards(field,value):
    row = product();row[field] = value
    assert web.web_product_cards([SUMMARY],load=lambda *a: row) == []


def test_network_error_does_not_lose_answer():
    def fail(*args):raise TimeoutError()
    assert web.web_product_cards([SUMMARY],load=fail) == []


def test_cache_avoids_network_but_rechecks_price():
    calls=[]
    def load(*args):calls.append(args);return product()
    assert web.web_product_cards([SUMMARY],load=load)
    assert web.web_product_cards([SUMMARY],load=load)
    assert len(calls) == 1
    assert web.web_product_cards([{**SUMMARY,'price':999}],load=load) == []


def test_total_enrichment_budget_is_bounded():
    elapsed=[0]
    def load(sku,timeout):elapsed[0]+=timeout;raise TimeoutError()
    summaries=[{**SUMMARY,'sku':str(i)} for i in range(5)]
    assert web.web_product_cards(summaries,load=load,clock=lambda:elapsed[0]) == []
    assert elapsed[0] <= 2.5
