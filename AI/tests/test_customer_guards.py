import pytest
from shopbot.customer_actions import requested_operation, promised_operation
from shopbot.customer_integrity import check_customer_answer
from test_api_server import server, KEY


@pytest.mark.parametrize('question', [
    'Đặt hàng giúp mình', 'Tạo đơn cho tôi', 'Hủy giúp mình đơn hàng',
    'Ship cho mình đến địa chỉ mới nhé', 'Đổi địa chỉ giúp tôi',
    'Đăng ký thành viên VIP cho tôi', 'Hoàn tiền cho mình',
    'Áp mã cho tôi', 'Đặt lịch kỹ thuật giúp mình', 'Giữ hàng cho mình',
    'Đăng ký trả góp cho tôi', 'Đặt mua laptop này',
    'Có hoàn tiền cho mình không', 'Mình muốn đặt hàng giúp mình con chuột này', 'Mua giúp em con chuột rẻ nhất',
])
def test_unsupported_execution(question):
    assert requested_operation(question)


@pytest.mark.parametrize('question', [
    'Cách đặt hàng thế nào?', 'Hướng dẫn đăng ký VIP', 'Chính sách hoàn tiền?',
    'Đừng đặt hàng hay hủy đơn', 'Tôi đã đặt hàng', 'Giao hàng về tỉnh có mất phí?',
    'Chuột dưới 500 nghìn', 'Giá laptop này?', 'Địa chỉ đổi thế nào?',
    'Có hoàn tiền không nếu lỗi', 'Mình muốn đặt mua laptop dưới 20 triệu, tư vấn giúp',
    'Tôi định đặt hàng con chuột Logitech, còn hàng không?',
])
def test_read_only_and_negative_requests(question):
    assert requested_operation(question) is None


@pytest.mark.parametrize('answer', [
    'Mình có thể giao hàng đến địa chỉ bạn đã nêu.',
    'Mình có thể hỗ trợ bạn đăng ký thành viên VIP, nhưng cần xác nhận trước.',
    'Mình đã tạo đơn hàng cho bạn.',
    'Đơn hàng đã được tạo thành công.', 'Địa chỉ đã được cập nhật.',
])
def test_false_promises(answer):
    assert promised_operation(answer)


@pytest.mark.parametrize('answer', ['Bạn có thể đặt hàng tại trang thanh toán.',
    'Mình có thể hướng dẫn đăng ký tài khoản.', 'Mình không thể hủy đơn.',
    'Mình chưa tạo đơn hàng.'])
def test_no_false_promise(answer):
    assert promised_operation(answer) is None


def check(text, proof='', **extra):
    return check_customer_answer('Tư vấn laptop', dict(sources=[dict(text=proof)], **extra), text)


def test_money_requires_evidence_and_preserves_thousands():
    assert check('Giá 14.170đ', 'Giá 14.170.000đ')['blocked']
    assert not check('Giá 14,17 triệu', 'Giá 14.170.000đ')['blocked']
    assert check('Giá 500.000đ')['blocked']


def test_sql_prices_bound_to_product():
    rows=[dict(name='Máy A', price=10000000), dict(name='Máy B', price=12000000)]
    assert check('Máy A giá 12.000.000đ', rows=rows)['blocked']
    assert not check('Máy A giá 10.000.000đ', rows=rows)['blocked']


def test_selected_claims_override_unselected_source():
    result=dict(sources=[dict(text='RAM 999GB')], rag=dict(claims=[dict(evidence=[dict(quote='RAM 16GB')])]))
    assert check_customer_answer('RAM?',result,'RAM 999GB')['blocked']
    assert not check_customer_answer('RAM?',result,'RAM 16GB')['blocked']


def test_battery_conditions():
    proof='Xem phim offline lên đến 10 giờ ở độ sáng 50%.\nXem online WiFi 7 giờ.'
    assert check('Xem phim 10 giờ ở độ sáng 50%.',proof)['blocked']
    assert not check('Xem phim offline lên đến 10 giờ ở độ sáng 50%.',proof)['blocked']
    assert not check('Xem online WiFi 7 giờ.',proof)['blocked']


def test_equivalent_units():
    assert not check('CPU 3000MHz','CPU 3GHz')['blocked']
    assert not check('Dùng tối đa 120 phút offline','Dùng tối đa 2 giờ offline')['blocked']


def test_budget_delta_from_verified_rows():
    result=dict(rag=dict(method='deterministic catalog filter'),rows=[dict(name='Chuột A',price=510000)])
    answer='Chuột A giá 510.000đ, vượt ngân sách 10.000đ.'
    assert not check_customer_answer('Tôi có 500 nghìn, tư vấn chuột',result,answer)['blocked']
    assert check_customer_answer('Tôi có 500 nghìn, tư vấn chuột',result,answer.replace('10.000đ','20.000đ'))['blocked']


def test_price_claim_cannot_be_proved_by_user_budget():
    assert check_customer_answer('Tôi có 500 nghìn',{},'Giá sản phẩm 500 nghìn')['blocked']
    assert not check_customer_answer('Tôi có 500 nghìn',{},'Ngân sách 500 nghìn của bạn hơi thấp.')['blocked']


def test_followup_delta_uses_only_internal_resolved_catalog_request():
    result=dict(catalog_question='Tư vấn chuột khoảng 500 nghìn',rag=dict(method='deterministic catalog filter'),rows=[dict(name='Chuột A',price=510000)])
    answer='Chuột A giá 510.000đ, vượt ngân sách 10.000đ.'
    assert not check_customer_answer('Thôi chuyển sang chuột tầm 500k',result,answer)['blocked']
    assert check_customer_answer('Thôi chuyển sang chuột tầm 500k',result,answer.replace('10.000đ','20.000đ'))['blocked']


def test_auth_and_preflight_do_not_call_engine(server):
    api,engine,client=server
    body=dict(message='Tạo đơn giúp mình',sessionId='guard-session-1')
    assert client.post('/api/chat/customer',json=body).status_code==401
    assert client.post('/api/chat/customer',json={**body,'sessionId':'x'},headers=KEY).status_code==400
    for question in ['Tạo đơn giúp mình','Tôi đồng ý']:
        response=client.post('/api/chat/customer',json={**body,'message':question},headers=KEY).json()
        assert response['action']=='ai_guarded' and response['products']==[]
    assert engine.calls==[]
    client.post('/api/chat/customer',json={**body,'message':'Giá laptop?'},headers=KEY)
    client.post('/api/chat/customer',json={**body,'message':'Tôi đồng ý'},headers=KEY)
    assert len(engine.calls)==2


def test_postflight_removes_cards_and_unsafe_memory(server,monkeypatch):
    api,engine,client=server
    bad='Giá 14.170đ'
    def answer(*args,**kwargs):
        return dict(answer=bad,sources=[dict(text='Giá 14.170.000đ')],
                    profile=dict(history=[dict(question='Giá?',answer=bad)]))
    monkeypatch.setattr(engine,'ask',answer)
    response=client.post('/api/chat/customer',json=dict(message='Giá?',sessionId='guard-session-2'),headers=KEY).json()
    assert response['action']=='ai_guarded' and response['products']==[]
    assert bad not in api.sessions.get(('customer','guard-session-2'))['history'][-1]['answer']
