"""Side-by-side comparison of two named products, built from the shop database only.

"So sánh Acer Swift Go 14 với HP 15-fd0202TU" used to get a few loose spec lines about one
of the two. Here both products' price and main specs come from `products` and
`product_facts`, and the differences are computed (price gap, weight gap, dedicated GPU),
never generated.
"""
import json
import re
import sqlite3
from .budget_advice import NOTE, _specs, vnd
from .product_lookup import _key, match_products
from .retrieval import normalize
from .store import connect

COMPARE = re.compile(r'\b(?:so sanh|so voi|vs|khac (?:gi|nhau)|khac biet|hon kem|nen (?:chon|lay|mua) (?:con |may )?nao)\b')


def _line(name, price, s):
    parts = [vnd(int(price))]
    if s['cpu']:
        parts.append(str(s['cpu']))
    if s['gpu']:
        parts.append(str(s['gpu']) + (' (card rời)' if s['dedicated'] else ''))
    if s['ram']:
        parts.append('RAM ' + str(s['ram']))
    screen = ' '.join(str(x) for x in [s['display'], f"({s['resolution']})" if s['resolution'] else None] if x)
    if screen:
        parts.append('màn hình ' + screen + (f", {s['refresh']} Hz" if s['refresh'] else ''))
    if s['weight']:
        parts.append(f"{s['weight']:g} kg".replace('.', ','))
    return f'{name}\n- ' + '\n- '.join(parts)


def compare(question, db_path):
    """A reply dict (answer, rows) when the question compares exactly two catalog products, else None."""
    q = normalize(question)
    if not COMPARE.search(q):
        return None
    try:
        with connect(db_path, readonly=True) as con:
            rows = con.execute('SELECT p.name, p.price, p.stock, f.record_json FROM products p '
                               'LEFT JOIN product_facts f USING(sku) WHERE p.price > 0').fetchall()
    except sqlite3.Error:
        return None
    named = match_products(q, rows)
    if len(named) != 2:
        return None
    # Keep the order the customer named them in.
    def position(row):
        tokens = _key(row[0]).split()
        spots = [q.find(' '.join(tokens[i:i + 2])) for i in (0, 1) if len(tokens) > i + 1]
        return min([x for x in spots if x >= 0] or [len(q)])
    named = sorted(named, key=position)
    (a, pa, ka, ra), (b, pb, kb, rb) = named
    sa, sb = (_specs(json.loads(r) if r else {}) for r in (ra, rb))
    notes = []
    if pa != pb:
        cheap, dear = (a, b) if pa < pb else (b, a)
        notes.append(f'{cheap} rẻ hơn {vnd(abs(int(pa) - int(pb)))}')
    if sa['weight'] and sb['weight'] and abs(sa['weight'] - sb['weight']) >= 0.05:
        light = a if sa['weight'] < sb['weight'] else b
        notes.append(f"{light} nhẹ hơn {abs(sa['weight'] - sb['weight']):.2f} kg".replace('.', ','))
    if sa['dedicated'] != sb['dedicated']:
        notes.append(f"{a if sa['dedicated'] else b} có card đồ họa rời, hợp chơi game và đồ họa hơn")
    if sa['pixels'] and sb['pixels'] and sa['pixels'] != sb['pixels']:
        notes.append(f"{a if sa['pixels'] > sb['pixels'] else b} có màn hình độ phân giải cao hơn")
    body = '\n\n'.join([_line(a, pa, sa), _line(b, pb, sb)])
    diff = ('Khác biệt chính: ' + '; '.join(notes) + '.') if notes else ''
    answer = '\n\n'.join(x for x in [f'So sánh theo dữ liệu của shop:', body, diff, NOTE] if x)
    return dict(answer=answer, rows=[dict(name=a, price=int(pa), stock=int(ka or 0)), dict(name=b, price=int(pb), stock=int(kb or 0))])
