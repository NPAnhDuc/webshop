"""A whole desktop PC within the customer's budget, assembled from the shop's own parts.

"Lên cho mình cấu hình máy tính dưới 50 triệu chơi game" used to reach the nearest article
(Photoshop RAM advice). Here every part and price comes from `products` / `product_facts`,
the parts are checked to fit together, and the total is computed.

Fit rules use the fields the records hold, plus a little platform knowledge the records lack.
That knowledge is marked EXTERNAL below and listed in documnets/team/NGUON_DU_LIEU.md:
- CPU socket = mainboard socket. CPU records have no socket field; it follows from the
  microarchitecture (SOCKET_BY_ARCH, EXTERNAL).
- RAM generation = the mainboard's. RAM speed records are [generation, MT/s]. AM4 boards take
  DDR4 and AM5 boards DDR5; the shop's LGA1700 boards are the DDR5 versions, a DDR4 board
  carries "DDR4" in its name (EXTERNAL).
- Power supply wattage >= the card's minimum in CARDS (EXTERNAL, set at or above the makers'
  recommended system power, so it also covers the CPU).
- The case type fits the mainboard form factor (CASE_FITS, EXTERNAL).
"""
import json
import re
import sqlite3
from itertools import product as cartesian

from .budget_advice import NOTE, money, money_matches, vnd
from .retrieval import normalize
from .store import connect

# A request to assemble a desktop: a build verb before a machine word, "cấu hình PC/máy tính",
# or a desktop named with its use. A bare "PC" ("chuột cho PC") is not enough.
BUILD = re.compile(
    r'\b(?:build|lap|rap|len)(?: \w+){0,2} (?:pc|may tinh|bo may|bo pc|cau hinh|desktop)\b'
    r'|\b(?:rap|lap) (?:may|bo)\b'
    r'|\bcau hinh (?:pc|may tinh|may tinh ban|may ban|desktop|choi game|gaming|de choi game)\b'
    r'|\b(?:bo pc|bo may tinh|pc|may tinh ban|may tinh de ban|desktop) (?:de )?(?:choi game|gaming|van phong|do hoa|hoc tap|lam viec|dung phim)\b')
# Questions about a laptop, an order or two named products are answered elsewhere.
NOT_A_BUILD = re.compile(r'\b(?:laptop|xach tay|notebook|macbook|don hang|huy|giao (?:chua|hang)|doi tra|bao hanh'
                         r'|so sanh|so voi|vs)\b')
GAMING = re.compile(r'\b(?:game|gaming|choi game|stream)\b')
CREATIVE = re.compile(r'\b(?:do hoa|thiet ke|dung phim|edit video|render|3d)\b')
OFFICE = re.compile(r'\b(?:van phong|hoc tap|hoc online|ke toan|lam viec|word|excel|lap trinh)\b')
PLAIN_VND = re.compile(r'\b(\d{1,3}(?:[.,]\d{3}){2,})\s*(?:d|dong|vnd)?\b')
CAP = re.compile(r'\b(?:duoi|nho hon|toi da|khong qua|khong vuot qua)\b')
FLOOR_ONLY = re.compile(r'\b(?:tren|hon)\b')

SOCKET_BY_ARCH = {'Alder Lake': 'LGA1700', 'Raptor Lake': 'LGA1700', 'Raptor Lake Refresh': 'LGA1700',
                  'Zen 3': 'AM4', 'Zen 4': 'AM5', 'Zen 5': 'AM5'}  # EXTERNAL
# Chipset -> (tier, minimum PSU watts), EXTERNAL. Tiers order the cards weakest first; price
# cannot, since the shop's RTX 4060 Ti costs more than its RTX 4070 Ti SUPER.
CARDS = {'GeForce RTX 3060 12GB': (1, 650), 'GeForce RTX 4060 Ti': (2, 650), 'GeForce RTX 5060 Ti': (3, 650),
         'GeForce RTX 4070 Ti SUPER': (4, 750)}
UNKNOWN_CARD = (0, 750)
PSU_NO_CARD = 450
CASE_FITS = {'ATX Mid Tower': {'ATX', 'Micro ATX', 'Mini ITX'}, 'Mini ITX Desktop': {'Mini ITX'}}  # EXTERNAL
PARTS = ('cpu', 'motherboard', 'memory', 'video-card', 'internal-hard-drive', 'power-supply', 'case')
LABEL = {'cpu': 'CPU', 'motherboard': 'Mainboard', 'memory': 'RAM', 'video-card': 'Card đồ họa',
         'internal-hard-drive': 'SSD', 'power-supply': 'Nguồn', 'case': 'Vỏ case'}
PRIORITY = {'gaming': 'chơi game: ưu tiên card đồ họa mạnh nhất trong tầm tiền, sau đó CPU, RAM 32 GB',
            'creative': 'đồ họa/dựng phim: ưu tiên CPU nhiều nhân, RAM lớn, rồi card đồ họa',
            'office': 'văn phòng/học tập: đủ dùng với chi phí thấp, RAM 32 GB, SSD 1 TB'}
NOT_INCLUDED = ('Chưa gồm tản nhiệt CPU, màn hình, bàn phím, chuột và hệ điều hành; shop chưa bán tản nhiệt CPU, '
                'bạn hỏi nhân viên nếu CPU đã chọn cần tản rời. Cấu hình chọn theo dữ liệu linh kiện của shop, '
                'không cam kết số khung hình cho từng game.')
# No sample amount: the customer-side money check blocks a figure no database row backs.
ASK_BUDGET = ('Bạn dự định chi tối đa bao nhiêu triệu cho cả bộ máy, và dùng để chơi game, '
              'làm đồ họa hay văn phòng? Mình sẽ ráp cấu hình từ linh kiện shop đang bán và kiểm tra các món lắp vừa nhau.')


def _use(q):
    return 'gaming' if GAMING.search(q) else 'creative' if CREATIVE.search(q) else 'office' if OFFICE.search(q) else None


def _ceiling(q):
    """The most the customer will spend, or None when no single upper amount is given.
    "dưới 50 triệu" → 49.999.999; "tầm 30 triệu" / "30 triệu" → 30.000.000; "từ 30 đến 40 triệu" →
    40.000.000; "trên 30 triệu" alone has no upper amount."""
    amounts = [money(m) for m in money_matches(q)]
    amounts += [int(re.sub(r'\D', '', m[1])) for m in PLAIN_VND.finditer(q)]
    amounts = [a for a in amounts if a >= 1_000_000]
    if not amounts or (len(amounts) == 1 and FLOOR_ONLY.search(q)):
        return None
    top = max(amounts)
    return top - 1 if len(amounts) == 1 and re.search(r'\b(?:duoi|nho hon)\b', q) else top


def build_request(question, pending=None):
    """(use or None, ceiling or None) for a desktop build request, else None.

    `pending` is the use remembered from the previous turn, when the bot asked for a budget:
    a reply that only gives an amount ("50 triệu") continues that request."""
    q = normalize(question)
    if NOT_A_BUILD.search(q):
        return None
    if BUILD.search(q):
        return _use(q), _ceiling(q)
    if pending and _ceiling(q):
        return _use(q) or (pending if pending in PRIORITY else None), _ceiling(q)
    return None


def _parts(db_path):
    with connect(db_path, readonly=True) as con:
        rows = con.execute('SELECT p.category, p.name, p.price, f.record_json FROM products p JOIN product_facts f USING(sku) '
                           'WHERE p.stock > 0 AND p.price > 0 AND p.category IN (%s)' % ','.join('?' * len(PARTS)), PARTS).fetchall()
    parts = {category: [] for category in PARTS}
    for category, name, price, record in rows:
        attributes = (json.loads(record or '{}').get('attributes') or {})
        part = dict(name=name, price=int(price), **_fit(category, name, attributes))
        if part.pop('usable', True):
            parts[category].append(part)
    return parts


def _fit(category, name, a):
    """The fields the fit checks and the reply use, for one part."""
    if category == 'cpu':
        socket = SOCKET_BY_ARCH.get(a.get('microarchitecture'))
        return dict(socket=socket, graphics=bool(a.get('graphics')), cores=a.get('core_count') or 0,
                    boost=a.get('boost_clock') or 0, usable=bool(socket))
    if category == 'motherboard':
        socket = a.get('socket')
        ddr = 4 if socket == 'AM4' or 'DDR4' in name.upper() else 5
        return dict(socket=socket, ddr=ddr, form=a.get('form_factor'), usable=bool(socket and a.get('form_factor')))
    if category == 'memory':
        speed, modules = a.get('speed') or [None], a.get('modules') or []
        size = modules[0] * modules[1] if len(modules) == 2 else 0
        return dict(ddr=speed[0], size=size, detail=f'DDR{speed[0]}' + (f', {size} GB' if size else ''), usable=speed[0] in (4, 5))
    if category == 'video-card':
        tier, watts = CARDS.get(a.get('chipset') or '', UNKNOWN_CARD)
        return dict(watts=watts, tier=tier, detail=f"{a['memory']} GB" if a.get('memory') else '')
    if category == 'internal-hard-drive':
        size = a.get('capacity') or 0
        return dict(size=size, detail=(f'{size // 1000} TB' if size >= 1000 else f'{size} GB') if size else '')
    if category == 'power-supply':
        watts = a.get('wattage') or 0
        return dict(watts=watts, detail=f'{watts}W' if watts else '', usable=bool(watts))
    if category == 'case':
        return dict(fits=CASE_FITS.get(a.get('type'), set()), usable=a.get('type') in CASE_FITS)
    return {}


def _rank(use, build, total):
    """Sort key of a build for a use: larger is better; the last item prefers the cheaper build."""
    cpu, card, ram, ssd = (build[k] for k in ('cpu', 'video-card', 'memory', 'internal-hard-drive'))
    tier = card['tier'] if card else 0
    if use == 'gaming':
        return tier, cpu['price'], min(ram['size'], 32), ssd['size'], -total
    if use == 'creative':
        return cpu['cores'], cpu['boost'], min(ram['size'], 64), tier, ssd['size'], -total
    return min(ram['size'], 32), min(ssd['size'], 1000), -total


def best_build(parts, use, ceiling, *, cheapest=False):
    """The highest-ranked fitting build at or under `ceiling` (or the cheapest fitting one), else None.
    Mainboard, power supply and case add nothing to the ranking, so each is the cheapest that fits."""
    best, best_key = None, None
    cards = parts['video-card'] + ([None] if use != 'gaming' else [])
    for cpu, card in cartesian(parts['cpu'], cards):
        if card is None and not cpu['graphics']:
            continue  # no picture without a card or built-in graphics
        need = card['watts'] if card else PSU_NO_CARD
        psu = min((p for p in parts['power-supply'] if p['watts'] >= need), key=lambda p: p['price'], default=None)
        board = min((b for b in parts['motherboard'] if b['socket'] == cpu['socket']), key=lambda b: b['price'], default=None)
        if psu is None or board is None:
            continue
        case = min((c for c in parts['case'] if board['form'] in c['fits']), key=lambda c: c['price'], default=None)
        if case is None:
            continue
        fixed = cpu['price'] + (card['price'] if card else 0) + psu['price'] + board['price'] + case['price']
        for ram, ssd in cartesian([r for r in parts['memory'] if r['ddr'] == board['ddr']], parts['internal-hard-drive']):
            total = fixed + ram['price'] + ssd['price']
            if total > ceiling:
                continue
            chosen = {'cpu': cpu, 'motherboard': board, 'memory': ram, 'video-card': card,
                      'internal-hard-drive': ssd, 'power-supply': psu, 'case': case}
            key = (-total,) if cheapest else _rank(use, chosen, total)
            if best_key is None or key > best_key:
                best, best_key = chosen, key
    return best


def _total(build):
    return sum(v['price'] for v in build.values() if v)


def suggest(question, db_path, pending=None):
    """A reply dict for a desktop build request, else None.

    Keys: answer (text), rows (parts with DB prices), evidence (the DB prices and the computed
    total, for the money check), ask (True when the bot asked for the budget), use."""
    asked = build_request(question, pending)
    if not asked:
        return None
    use, ceiling = asked
    if ceiling is None:
        return dict(answer=ASK_BUDGET, rows=[], evidence='', ask=True, use=use)
    try:
        parts = _parts(db_path)
    except sqlite3.Error:
        return None
    note = ''
    build = best_build(parts, use or 'gaming', ceiling)
    if build is None and use is None:
        # No use named and no gaming build fits: an office build may.
        build = best_build(parts, 'office', ceiling)
        note = 'Bạn chưa nêu nhu cầu và ngân sách này chưa đủ một bộ chơi game, nên đây là cấu hình văn phòng.'
    if build is None:
        floors = []
        for kind, label in (('office', 'văn phòng, không card rời'), ('gaming', 'chơi game')):
            if use in (None, kind) or (use == 'creative' and kind == 'office'):
                floor = best_build(parts, kind, float('inf'), cheapest=True)
                if floor:
                    floors.append((label, _total(floor)))
        text = ('Với ngân sách này mình chưa ráp được một bộ đủ linh kiện từ hàng shop đang có. '
                + ('Bộ rẻ nhất ráp được hiện là ' + '; '.join(f'{vnd(t)} ({label})' for label, t in floors) + '.' if floors
                   else 'Hiện shop chưa đủ linh kiện còn hàng để ráp một bộ máy hoàn chỉnh.')
                + ' Bạn có thể nâng ngân sách hoặc xem laptop trong tầm giá.')
        evidence = '\n'.join(f'Bộ rẻ nhất ({label}): {vnd(t)}' for label, t in floors)
        return dict(answer=text, rows=[], evidence=evidence, ask=False, use=use)
    use = use or ('office' if note else 'gaming')
    order = [k for k in PARTS if build[k]]
    total = _total(build)
    lines = []
    for i, k in enumerate(order, 1):
        part = build[k]
        lines.append(f"{i}. {LABEL[k]}: {part['name']} – {vnd(part['price'])}" + (f" ({part['detail']})" if part.get('detail') else ''))
    if not build['video-card']:
        lines.append('Không lắp card đồ họa rời: CPU này có đồ họa tích hợp để xuất hình.')
    cpu, board, ram, psu = (build[k] for k in ('cpu', 'motherboard', 'memory', 'power-supply'))
    checks = [f"CPU và mainboard cùng socket {cpu['socket']}", f"RAM DDR{ram['ddr']} đúng chuẩn mainboard",
              f"nguồn {psu['watts']}W" + (' đủ cho card đồ họa đã chọn' if build['video-card'] else ''),
              f"vỏ case vừa mainboard {board['form']}"]
    answer = '\n'.join(x for x in [note, f'Cấu hình gợi ý ({PRIORITY[use]}), tổng {vnd(total)}, ráp từ linh kiện shop đang có:',
                                   *lines, '', 'Đã kiểm tra lắp vừa: ' + '; '.join(checks) + '.', NOT_INCLUDED, NOTE] if x is not None)
    evidence = '\n'.join([f"{build[k]['name']}: {vnd(build[k]['price'])}" + (f" ({build[k]['detail']})" if build[k].get('detail') else '')
                          for k in order] + [f'Tổng: {vnd(total)}'])
    rows = [dict(name=build[k]['name'], price=build[k]['price']) for k in order]
    return dict(answer=answer.lstrip('\n'), rows=rows, evidence=evidence, ask=False, use=use)
