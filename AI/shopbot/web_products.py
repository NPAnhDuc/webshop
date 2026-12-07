"""Resolve AI summaries to real storefront products, never fabricate cart variants."""
import json
import os
import time
from threading import Lock
from urllib.parse import quote, urljoin
from urllib.request import urlopen

# Storefront API that serves product cards; override for local or staging runs.
CATALOG = os.environ.get('SHOP_CATALOG_URL', 'https://webshop-cwnn.onrender.com').rstrip('/')
_cache = {}
_lock = Lock()


def _load(sku, timeout):
    with urlopen(CATALOG + '/api/products/' + quote(sku, safe=''), timeout=timeout) as response:
        return json.load(response).get('data')


_stock_cache = {}


def _load_stock(sku, timeout):
    with urlopen(CATALOG + '/api/products/' + quote(sku, safe='') + '/stock', timeout=timeout) as response:
        return {'stockStatus': json.load(response).get('data')}


def web_stock(sku, *, load=None, timeout=1.5, clock=time.monotonic):
    """What the storefront shows for one product: ('in_stock'|'low_stock'|'out_of_stock', available qty), else None.

    Customers see the web shop's inventory, not the simulated warehouse in shop.sqlite, so stock
    answers for customers come from here. None when the storefront cannot be reached in time."""
    with _lock:
        cached = _stock_cache.get(sku)
    if load is None and cached and clock() - cached[0] < 60:
        return cached[1]
    try:
        product = (load or _load_stock)(sku, timeout)
        stock = product.get('stockStatus') if isinstance(product, dict) else None
        status, qty = stock.get('status'), stock.get('availableQty')
    except Exception:
        return None
    if status not in ('in_stock', 'low_stock', 'out_of_stock') or not isinstance(qty, (int, float)):
        return None
    if load is None:
        with _lock:
            if len(_stock_cache) >= 256:
                _stock_cache.clear()
            _stock_cache[sku] = (clock(), (status, int(qty)))
    return status, int(qty)


def web_product_cards(summaries, *, load=None, clock=time.monotonic):
    """Bound enrichment to 2.5 seconds; omit unresolved cards, preserve answer text.

    The old deployed widget requires specs and real variants. Price/name/identity
    must agree with the AI database before a card can be displayed or purchased.
    """
    load = load or _load
    deadline = clock() + 2.5
    cards = []
    for summary in summaries[:5]:
        sku = str(summary.get('sku', ''))
        if not sku:
            continue
        with _lock:
            cached = _cache.get(sku)
        product = cached[1] if cached and clock() - cached[0] < 300 else None
        if product is None:
            remaining = deadline - clock()
            if remaining <= 0:
                break
            try:
                product = load(sku, min(1.5, remaining))
            except Exception:
                # Catalog connectivity must never turn an AI answer into a 500.
                continue
        if not isinstance(product, dict):
            continue
        if (product.get('id') != sku or product.get('name') != summary.get('name')
                or product.get('price') != summary.get('price')
                or not isinstance(product.get('slug'), str) or not product['slug']
                or not isinstance(product.get('specs'), dict)
                or not isinstance(product.get('variants'), list) or not product['variants']):
            continue
        variants = product['variants']
        if not all(isinstance(v, dict) and isinstance(v.get('id'), str) and v['id']
                   and v.get('productId') == sku and isinstance(v.get('price'), (int, float)) for v in variants):
            continue
        with _lock:
            if len(_cache) >= 256:
                _cache.clear()
            _cache[sku] = (clock(), product)
        card = {k: v for k, v in product.items() if k not in {'costPrice', 'variants'}}
        card['variants'] = [{k: v for k, v in variant.items() if k != 'costPrice'} for variant in variants]
        card['sku'] = sku
        card['imageUrl'] = urljoin(CATALOG, product.get('imageUrl') or '')
        cards.append(card)
    return cards
