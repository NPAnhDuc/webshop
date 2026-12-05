from shopbot.budget_advice import request


def test_resolution_words_are_not_money():
    assert request('Tư vấn màn hình 4K dưới 10 triệu')[0:2] == ('monitor', 'màn hình')
    assert request('Tư vấn màn hình 4K dưới 10 triệu')[4] == 10_000_000
    assert request('tư vấn laptop 2k dưới 30 triệu')[4] == 30_000_000


def test_thousands_units_still_read_as_money():
    assert request('tư vấn chuột dưới 300k')[4] == 300_000
    assert request('tư vấn chuột dưới 300 nghìn')[4] == 300_000


def test_office_use_ranks_office_laptops_first():
    import sqlite3
    from pathlib import Path
    from shopbot.budget_advice import advise
    db = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
    out = advise('Tư vấn laptop văn phòng dưới 20 triệu', db)
    with sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True) as con:
        office = {n for (n,) in con.execute("""SELECT p.name FROM products p JOIN product_facts f USING(sku)
                  WHERE p.category='laptop' AND f.segment='office' AND p.stock>0 AND p.price<20000000""")}
    assert out['criterion'].startswith('máy văn phòng') and len(out['rows']) == 3
    assert all(r['name'] in office for r in out['rows'])
    gaming = advise('Tư vấn laptop chơi game dưới 20 triệu', db)
    assert gaming['criterion'].startswith('ưu tiên máy có card')


def test_says_when_no_item_reaches_the_asked_resolution():
    from pathlib import Path
    from shopbot.budget_advice import advise
    db = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
    out = advise('Tư vấn màn hình 4K dưới 10 triệu', db)
    assert 'không có màn hình 4K' in out['answer'] and out['rows']


def test_light_still_wins_over_office_words():
    from pathlib import Path
    from shopbot.budget_advice import advise
    db = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
    assert advise('Tư vấn laptop mỏng nhẹ để làm việc dưới 20 triệu', db)['criterion'] == 'nhẹ nhất trước'
    assert advise('Tư vấn laptop nhẹ cho sinh viên dưới 16 triệu', db)['criterion'] == 'nhẹ nhất trước'


def test_follow_up_keeps_4k_and_office_and_does_not_read_4k_as_money():
    from shopbot.customer_context import prepare
    profile = {}
    rewritten, clarify = prepare('Tư vấn màn hình 4K dưới 10 triệu', profile)
    assert clarify is None and profile['customer_advice']['budget'] == 10_000_000
    assert '4k' in profile['customer_advice']['preferences']
    profile = {}
    prepare('Tư vấn laptop văn phòng dưới 20 triệu', profile)
    assert 'office' in profile['customer_advice']['preferences']


def test_web_reply_keeps_the_no_4k_finding_and_co_gi_is_a_pick_request():
    from pathlib import Path
    from shopbot.budget_advice import advise, request
    from shopbot.customer_reply import customer_reply
    db = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
    q = 'Tư vấn màn hình 4K dưới 10 triệu'
    out = advise(q, db)
    result = dict(rag=dict(method='deterministic catalog filter'), rows=out['rows'], catalog_question=q)
    reply = customer_reply(q, result, out['answer'])
    assert reply.startswith('Trong tầm dưới 10.000.000đ, shop không có màn hình 4K nào còn hàng.')
    picked = request('Sinh viên cần máy nhẹ để mang đi học, dưới 16 triệu có gì?')
    assert picked and picked[0] == 'laptop' and picked[4] == 16_000_000
    assert advise('Sinh viên cần máy nhẹ để mang đi học, dưới 16 triệu có gì?', db)['criterion'] == 'nhẹ nhất trước'
