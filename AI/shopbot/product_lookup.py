"""Price and stock of one named product, read straight from the shop database.

"MSI Modern 15 B12M giá bao nhiêu, còn hàng không?" has a single exact answer in
`products`. The router sent it to a refusal even though the shop holds the number.
Nothing is generated; two products, an order or a discount stay on the normal path.

Customers see the web shop's inventory, which is not the simulated warehouse in
shop.sqlite. With SHOP_WEB_STOCK=1 (set for the deployed site) a customer's stock answer
comes from the storefront API; if that API cannot be reached, the reply says where to look
instead of quoting the simulated stock.
"""
import os
import re
import sqlite3
from .budget_advice import CATEGORIES, NOTE, vnd
from .retrieval import normalize
from .store import connect

PRICE = re.compile(r'\b(?:gia|bao nhieu tien|het bao nhieu|ban bao nhieu)\b')
STOCK = re.compile(r'\b(?:con hang|het hang|co hang|co san|ton kho|con khong|con bao nhieu)\b')
# Same word, another meaning: "giá vốn", "đánh giá", "tham gia", "hàng giả".
NOT_PRICE = re.compile(r'\bgia (?:von|nhap|si|tri|su|dinh|dung|do|canh|thanh|goc|treo)\b|\b(?:danh|tham|hang|quoc|ngoai) gia\b')
# The shop can read a price; it cannot promise, reserve or discount through this path.
OUT_OF_SCOPE = re.compile(r'\b(?:dat|giu|chot don|mua giup|len don|giao|ship|thanh toan|tra gop|bao hanh|doi tra|'
                          r'nhap|giam gia|khuyen mai|voucher|uu dai|so voi|so sanh)\b')
# The buyer's own plan ("mình định đặt hàng X, còn hàng không?") is a stock question, not an order request.
OWN_PLAN = re.compile(r'\b(?:dinh|muon|se|sap|tinh) (?:dat|mua)(?: hang| mua)?\b')
ANAPHORA = re.compile(r'\b(?:no|may (?:nay|do|vua noi)|con (?:nay|do)|san pham (?:nay|do|vua noi))\b')


def _key(name):
    return normalize(re.sub(r'\s*\([^)]*\)', '', name)).strip()


def _named(text, rows):
    """Rows whose name is in the text; "X Pro" hides "X" when both match."""
    found = [r for r in rows if re.search(r'(?<!\w)' + re.escape(_key(r[0])) + r'(?!\w)', text)]
    return [r for r in found if not any(o is not r and _key(r[0]) in _key(o[0]) for o in found)]


SUFFIX = {'ti', 'super', 'pro', 'max', 'plus', 'ultra', 'mini', 'air', 'lite', 'x3d', 'xt', 'xtx', 'oled', 'gaming'}


def _prefix_words(text, tokens):
    """How many leading tokens of a name appear consecutively, as whole words, in the text."""
    padded = f' {text} '
    k = 0
    while k < len(tokens) and f" {' '.join(tokens[:k + 1])} " in padded:
        k += 1
    return k


def _required(tokens):
    """Words a shortened name must keep: up to the first word with a digit (the model number) plus a
    following variant word ("rtx 4060 ti"); every word when the name has no digit ("macbook air")."""
    digit = next((i for i, t in enumerate(tokens) if any(c.isdigit() for c in t)), None)
    if digit is None:
        return len(tokens)
    need = digit + 1
    if need < len(tokens) and tokens[need] in SUFFIX:
        need += 1
    return need


def match_products(text, rows):
    """Products named in the text.

    Exact names win ("X Pro" hides "X"). A shortened name counts only when it keeps the model
    number and its variant ("Acer Swift Go 14" for "Acer Swift Go 14 SFG14-41-R5RB", "MacBook Air"
    for "Apple MacBook Air (Late 2020)"). "RTX 4060" never answers for an "RTX 4060 Ti", a series
    shared by several products ("Ryzen 5") matches none of them, the longest match wins, and a
    name already matched exactly does not pull in a longer one that starts with it.
    """
    text = ' '.join(re.sub(r'[^\w\-]+', ' ', text).split())
    exact = _named(text, rows)
    exact_keys = [_key(r[0]) for r in exact]
    scored = []
    for row in rows:
        if row in exact:
            continue
        key = _key(row[0])
        # Named in full but hidden by a longer exact name, or the start of a name matched exactly.
        if re.search(r'(?<!\w)' + re.escape(key) + r'(?!\w)', text) or any(key.startswith(k + ' ') for k in exact_keys):
            continue
        tokens = key.split()
        for body in ([tokens[1:]] if len(tokens) > 2 else []) + [tokens]:
            k = _prefix_words(text, body)
            if k >= max(2, _required(body)):
                scored.append((k, ' '.join(body[:k]), row))
                break
    phrases = {}
    for k, phrase, row in scored:
        phrases.setdefault(phrase, []).append(row)
    loose = [(k, phrase, row) for k, phrase, row in scored if len(phrases[phrase]) == 1]
    # Longest match wins over a shorter phrase it contains ("ryzen 7 9800x3d" over "ryzen 7").
    loose = [(k, ph, r) for k, ph, r in loose if not any(o_ph != ph and ph in o_ph for _, o_ph, _ in loose)]
    return exact + [row for _, _, row in loose]


def product_names(db_path):
    """Every product the shop sells; empty when the database cannot be read."""
    try:
        with connect(db_path, readonly=True) as con:
            return [row[0] for row in con.execute('SELECT name FROM products WHERE price > 0')]
    except sqlite3.Error:
        return []


def _stock_text(role, sku, stock, web_stock):
    if role == 'admin':
        return 'hết hàng' if stock <= 0 else f'còn {stock} sản phẩm'
    if web_stock is None:
        return 'hết hàng' if stock <= 0 else 'còn hàng'
    found = web_stock(sku) if sku else None
    if not found:
        return 'tình trạng hàng bạn xem giúp ở trang sản phẩm (mình chưa đọc được kho của web lúc này)'
    status, qty = found
    return {'out_of_stock': 'hết hàng', 'low_stock': f'sắp hết (còn {qty})'}.get(status, 'còn hàng') + ' theo kho trên web'


def _web_stock_source(web_stock):
    if web_stock is not None:
        return web_stock
    if os.environ.get('SHOP_WEB_STOCK') == '1':
        from .web_products import web_stock as storefront
        return storefront
    return None


def lookup(question, role, db_path, subject='', *, web_stock=None):
    """A reply dict (answer, rows, name) for one product's price or stock, else None.

    A customer asking stock of a brand in a category ("chuột Logitech còn hàng không?") gets
    the matching products listed, at most four."""
    q = normalize(question)
    asks_price = bool(PRICE.search(NOT_PRICE.sub(' ', q)))
    asks_stock = bool(STOCK.search(q))
    if not (asks_price or asks_stock) or OUT_OF_SCOPE.search(OWN_PLAN.sub(' ', q)):
        return None
    try:
        with connect(db_path, readonly=True) as con:
            rows = con.execute('SELECT name, price, stock, sku, category FROM products WHERE price > 0').fetchall()
    except sqlite3.Error:
        try:
            with connect(db_path, readonly=True) as con:
                rows = [(n, p, s, None, None) for n, p, s in con.execute('SELECT name, price, stock FROM products WHERE price > 0')]
        except sqlite3.Error:
            return None
    source = _web_stock_source(web_stock) if role == 'customer' else None
    named = match_products(q, rows)
    if not named and subject and ANAPHORA.search(q):
        named = match_products(normalize(subject), rows)
    if len(named) == 1:
        name, price, stock, sku, _ = named[0]
        state = _stock_text(role, sku, stock, source)
        return dict(answer=f'{name}: giá {vnd(int(price))}, {state}.\n\n{NOTE}',
                    rows=[dict(name=name, price=int(price), stock=int(stock))], name=name)
    if named or role != 'customer' or not asks_stock:
        return None
    category = next((c for c, pattern, _ in CATEGORIES if re.search(pattern, q)), None)
    brands = {_key(r[0]).split()[0] for r in rows if r[4] == category} if category else set()
    brand = next((b for b in brands if re.search(r'(?<!\w)' + re.escape(b) + r'(?!\w)', q)), None)
    # Brand as the catalog writes it ('MSI', 'Logitech'), not str.capitalize().

    if not brand:
        return None
    same = [r for r in rows if r[4] == category and _key(r[0]).split()[0] == brand][:4]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(lambda r: _stock_text(role, r[3], r[2], source), same))
    lines = [f'- {r[0]}: giá {vnd(int(r[1]))}, {state}' for r, state in zip(same, states)]
    shown = same[0][0].split()[0] if same else brand
    return dict(answer=f'Shop có {len(same)} mẫu {shown} trong nhóm này:\n\n' + '\n'.join(lines) + f'\n\n{NOTE}',
                rows=[dict(name=n, price=int(p), stock=int(s)) for n, p, s, _, _ in same], name=None)
