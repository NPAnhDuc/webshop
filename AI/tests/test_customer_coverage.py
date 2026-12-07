"""Task 101: comparison of two products, stock as the web shows it, order status by code + phone."""
import os
from pathlib import Path

import pytest

from shopbot import order_lookup
from shopbot.product_compare import compare
from shopbot.product_lookup import lookup, match_products
from shopbot.retrieval import normalize
from test_api_server import KEY, server  # noqa: F401  (fixture)

DB = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
ROWS = [('Acer Nitro 5', 1, 1), ('Acer Nitro 5 Pro', 1, 1), ('Acer Swift Go 14 SFG14-41-R5RB', 1, 1),
        ('Apple MacBook Air (Late 2020)', 1, 1), ('Acer Aspire 3 A315-59-56VC', 1, 1)]


def names(text):
    return [r[0] for r in match_products(normalize(text), ROWS)]


def test_shortened_names_match_but_a_brand_alone_does_not():
    assert names('so sánh acer swift go 14 nhé') == ['Acer Swift Go 14 SFG14-41-R5RB']
    assert names('macbook air 2020 còn không') == ['Apple MacBook Air (Late 2020)']
    assert names('máy acer nào tốt') == []
    assert names('acer aspire có không') == []
    assert names('Acer Nitro 5 giá bao nhiêu') == ['Acer Nitro 5']
    assert names('Acer Nitro 5 Pro giá bao nhiêu') == ['Acer Nitro 5 Pro']


def test_stock_question_with_a_shortened_name_and_a_stated_plan():
    assert lookup('Máy MacBook Air 2020 còn hàng không?', 'customer', DB)['name'] == 'Apple MacBook Air (Late 2020)'
    listed = lookup('Mình định đặt hàng chuột Logitech, còn hàng không?', 'customer', DB)
    assert listed and listed['answer'].startswith('Shop có') and all('Logitech' in r['name'] for r in listed['rows'])
    assert lookup('Đặt giúp mình Dell Latitude 3430, còn hàng không?', 'customer', DB) is None


def test_customer_stock_comes_from_the_web_when_enabled():
    low = lookup('Dell Latitude 3430 còn hàng không?', 'customer', DB, web_stock=lambda sku: ('low_stock', 2))
    assert 'sắp hết (còn 2) theo kho trên web' in low['answer']
    down = lookup('Dell Latitude 3430 còn hàng không?', 'customer', DB, web_stock=lambda sku: None)
    assert 'trang sản phẩm' in down['answer'] and 'còn hàng' not in down['answer'].split('\n')[0]
    admin = lookup('Dell Latitude 3430 còn hàng không?', 'admin', DB, web_stock=lambda sku: ('low_stock', 2))
    assert 'theo kho trên web' not in admin['answer']


def test_web_stock_is_off_unless_configured(monkeypatch):
    monkeypatch.delenv('SHOP_WEB_STOCK', raising=False)
    assert lookup('Dell Latitude 3430 còn hàng không?', 'customer', DB)['answer'].startswith('Dell Latitude 3430: giá 15.500.000đ, còn hàng.')


def test_two_products_compared_from_the_database_in_the_order_named():
    out = compare('So sánh Acer Swift Go 14 với HP 15-fd0202TU', DB)
    text = out['answer']
    assert text.index('Acer Swift Go 14') < text.index('HP 15-fd0202TU')
    assert '15.900.000đ' in text and '15.500.000đ' in text
    assert 'HP 15-fd0202TU rẻ hơn 400.000đ' in text and 'nhẹ hơn 0,34 kg' in text
    assert [r['price'] for r in out['rows']] == [15_900_000, 15_500_000]
    assert compare('Acer Swift Go 14 với HP 15-fd0202TU', DB) is None  # no comparison word
    assert compare('So sánh Acer Swift Go 14 với máy khác', DB) is None  # only one product


ORDER = dict(orderCode='ORD-2026-1001', status='shipping', createdAt='2026-10-01T03:00:00.000Z', paymentStatus='pending',
             total=15_500_000, customerName='Nguyễn Văn A', customerPhone='0900000001', customerAddress='1 Đường X',
             items=[dict(productName='Dell Latitude 3430', qty=1)])


def test_order_status_needs_code_and_phone_and_never_shows_personal_data():
    calls = []

    def fetch(base, code, phone):
        calls.append((code, phone))
        return ORDER

    profile = {}
    assert order_lookup.handle('Laptop văn phòng nào tốt?', profile, base='x', fetch=fetch) is None
    assert 'mã đơn' in order_lookup.handle('Kiểm tra giúp mình tình trạng đơn hàng', profile, base='x', fetch=fetch)
    asked = order_lookup.handle('Đơn ORD-2026-1001 của mình đến đâu rồi?', profile, base='x', fetch=fetch)
    assert 'số điện thoại' in asked and profile == {'_order_code': 'ORD-2026-1001', '_order_turns': 0}
    reply = order_lookup.handle('0900 000 001', profile, base='x', fetch=fetch)
    assert calls == [('ORD-2026-1001', '0900000001')] and profile == {}
    assert reply.startswith('Đơn ORD-2026-1001: đang được giao.') and 'Dell Latitude 3430 × 1' in reply
    assert '15.500.000đ (chưa thanh toán)' in reply
    for private in ('Nguyễn Văn A', '0900000001', 'Đường X'):
        assert private not in reply
    assert profile == {}


def test_order_not_found_and_service_down():
    assert 'không tìm thấy' in order_lookup.handle('ORD-2026-1001 sđt 0900000001', {}, base='x', fetch=lambda *a: False)

    def down(*a):
        raise OSError('timeout')
    assert 'chưa tra được' in order_lookup.handle('ORD-2026-1001 sđt 0900000001', {}, base='x', fetch=down)


def test_customer_endpoint_answers_order_status_and_still_refuses_cancel(server, monkeypatch):  # noqa: F811
    _, _, client = server
    monkeypatch.setattr(order_lookup, '_fetch', lambda base, code, phone: ORDER)
    body = dict(sessionId='order-test-1')
    status = client.post('/api/chat/customer', json={**body, 'message': 'Kiểm tra đơn ORD-2026-1001, sđt 0900000001'}, headers=KEY).json()
    assert status['action'] == 'ai_order_lookup' and status['replyText'].startswith('Đơn ORD-2026-1001')
    cancel = client.post('/api/chat/customer', json={**body, 'message': 'Hủy giúp mình đơn ORD-2026-1001'}, headers=KEY).json()
    assert cancel['action'] == 'ai_guarded'


def test_review_findings_on_the_real_catalog():
    db = DB
    assert lookup('RTX 4060 giá bao nhiêu?', 'customer', db) is None or '4060 Ti' not in lookup('RTX 4060 giá bao nhiêu?', 'customer', db)['answer'].split(':')[0]
    assert compare('so sánh ryzen 5 với core i5', db) is None
    ryzen = lookup('Ryzen 7 9800X3D giá bao nhiêu?', 'customer', db)
    assert ryzen and '9800X3D' in ryzen['name']
    assert lookup('giá macbook air?', 'customer', db)['name'] == 'Apple MacBook Air (Late 2020)'


@pytest.mark.parametrize('message', ['đơn vị bảo hành ở đâu', 'cho mình xem laptop đơn giản', 'kiểm tra giúp đơn giá RTX 4060',
                                     'xem cách dọn dẹp laptop'])
def test_order_words_do_not_hijack_other_questions(message):
    assert order_lookup.handle(message, {}, base='x', fetch=lambda *a: ORDER) is None


def test_web_order_codes_code_and_phone_together_and_pending_expiry():
    seen = []
    fetch = lambda base, code, phone: seen.append((code, phone)) or ORDER
    assert order_lookup.handle('ORD-2026-1001 0900000001', {}, base='x', fetch=fetch).startswith('Đơn')
    assert order_lookup.handle('Đơn ORD-20261207-1234 sđt 090-000-0001', {}, base='x', fetch=fetch).startswith('Đơn')
    assert seen == [('ORD-2026-1001', '0900000001'), ('ORD-20261207-1234', '0900000001')]
    profile = {}
    order_lookup.handle('Đơn ORD-2026-1001 đến đâu rồi?', profile, base='x', fetch=fetch)
    assert order_lookup.handle('laptop văn phòng nào tốt', profile, base='x', fetch=fetch) is None
    assert order_lookup.handle('chuột nào rẻ', profile, base='x', fetch=fetch) is None
    assert order_lookup.handle('0900000001', profile, base='x', fetch=fetch) is None and '_order_code' not in profile
