from datetime import date
import pytest
from shopbot.customer_context import prepare,remember
from shopbot.budget_advice import request,advise
from shopbot.grounded_rag import answer
from test_budget_advice import db


def test_budget_update_and_preference_persist():
    p={}
    prepare('Tư vấn laptop khoảng 20 triệu màn hình đẹp',p)
    effective,clarify=prepare('Hạ xuống 18 triệu thôi nhé',p)
    assert not clarify and request(effective)[4]==18000000 and 'màn hình đẹp' in effective
    assert request(effective)[3]==18000000
    effective,_=prepare('Ưu tiên nhẹ để mang đi học',p)
    assert request(effective)[4]==18000000 and 'ưu tiên nhẹ' in effective


def test_slang_and_category_change_reset_requirements():
    p={};prepare('tu van laptop tam 20 trieu choi game',p)
    effective,_=prepare('thoi chuyen sang chuot tam 500k',p)
    assert request(effective)[0]=='mouse' and request(effective)[4]==500000
    assert 'chơi game' not in effective


def test_missing_budget_asks_once_then_accepts_short_amount():
    p={}
    _,clarify=prepare('Tư vấn laptop đi học',p)
    assert 'bao nhiêu tiền' in clarify
    effective,clarify=prepare('18 triệu',p)
    assert clarify is None and request(effective)[4]==18000000


def test_hard_budget_is_retained():
    p={};prepare('Tư vấn chuột khoảng 500 nghìn',p)
    effective,_=prepare('Không vượt ngân sách nhé',p)
    assert request(effective)[3]==500000
    effective,_=prepare('Vậy có con nào rẻ hơn không?',p)
    assert request(effective)[3]<500000


def test_negated_gaming_not_ranked_as_gaming():
    p={};prepare('Tư vấn laptop 20 triệu chơi game',p)
    effective,_=prepare('Mình không chơi game, ưu tiên nhẹ',p)
    assert 'chơi game' not in effective and 'nhẹ' in effective


def test_ordinal_keeps_original_choices_after_price_lookup():
    p={};remember(p,[dict(name='Máy A'),dict(name='Máy B')],'Tư vấn',recommendations=True)
    effective,_=prepare('Con đầu giá bao nhiêu?',p)
    assert 'Máy A' in effective
    remember(p,[dict(name='Máy A')],effective)
    effective,_=prepare('Con thứ hai thì sao?',p)
    assert effective=='Giá Máy B'
    effective,_=prepare('Con đó còn hàng không?',p)
    assert 'Máy B' in effective


def test_ambiguous_reference_asks_without_guessing():
    p={};remember(p,[dict(name='Máy A'),dict(name='Máy B')],'Tư vấn',recommendations=True)
    assert prepare('Con đó có tốt không?',p)[1]
    assert prepare('Con thứ ba?',p)[1]


def test_comparison_resolves_both_names_without_selecting_one():
    p={};remember(p,[dict(name='Máy A'),dict(name='Máy B')],'Tư vấn',recommendations=True)
    effective,_=prepare('So sánh con đầu và con thứ hai',p)
    assert 'Máy A' in effective and 'Máy B' in effective
    assert 'customer_selected' not in p


def test_explicit_new_topic_does_not_borrow_old_budget():
    p={};prepare('Tư vấn laptop 20 triệu',p)
    assert prepare('Đổi chủ đề, OLED là gì?',p)[0]=='Đổi chủ đề, OLED là gì?'
    assert prepare('Hạ xuống 18 triệu nhé',p)[0]=='Hạ xuống 18 triệu nhé'


def test_initial_request_preserves_unhandled_qualifiers():
    question='Tư vấn laptop khoảng 20 triệu cho phần mềm kế toán'
    assert prepare(question,{})[0]==question


def test_unknown_budget_does_not_repeat_budget_question():
    p={};prepare('Tư vấn laptop để học đồ họa',p)
    _,reply=prepare('Ngân sách mình cũng chưa rõ, bạn cứ tư vấn mấy mẫu tốt đi.',p)
    assert 'phần mềm' in reply and 'bao nhiêu tiền' not in reply
    _,reply=prepare('Tầm trung thôi nhé',p)
    assert 'phần mềm' in reply
    effective,reply=prepare('Tôi có 18 triệu',p)
    assert reply is None and request(effective)[4]==18000000


def test_no_budget_negative_gaming_is_acknowledged():
    p={};prepare('Cần tìm laptop cấu hình thật cao để chạy giả lập',p)
    _,reply=prepare('Mình hoàn toàn không chơi game nên không cần card rời quá khủng đâu.',p)
    assert 'không ưu tiên card' in reply and 'giả lập' in reply
    _,reply=prepare('Ưu tiên máy có nhiều RAM và chip đời mới là được.',p)
    assert 'CPU và RAM' in reply and 'phần mềm' in reply


def test_comparison_without_prior_list_asks_names():
    _,reply=prepare('So sánh giúp mình 2 con laptop bạn vừa gửi với.',{})
    assert 'tên hai sản phẩm' in reply


def test_single_choice_and_unaccented_reference():
    p={};remember(p,[dict(name='Chuột A')],'Tư vấn',recommendations=True)
    assert 'Chuột A' in prepare('con do con hang ko',p)[0]


def test_policy_followup_and_new_topic():
    p={};prepare('Tư vấn laptop 20 triệu',p)
    prepare('Shop có giao hàng về tỉnh không?',p)
    assert not p.get('customer_advice')
    assert 'giao hàng về tỉnh' in prepare('Mất mấy ngày?',p)[0]
    effective,_=prepare('Còn bảo hành chuột thì sao?',p)
    assert 'tỉnh' not in effective
    assert prepare('Mất mấy ngày?',p)[0]=='Mất mấy ngày?'


def test_no_context_does_not_invent_budget():
    p={};assert prepare('Hạ xuống 18 triệu nhé',p)==('Hạ xuống 18 triệu nhé',None)
    assert not p


def test_strict_budget_never_offers_over_budget_alternatives(db):
    result=advise('Tư vấn laptop tối đa 10 triệu',db)
    assert result['rows']==[] and 'không có' in result['answer']
    assert 'Gần ngân sách' not in result['answer'] and 'Slim 14' not in result['answer']


def test_three_turn_catalog_lookup_no_model(db,monkeypatch):
    monkeypatch.setattr('shopbot.grounded_rag.chat',lambda *a,**k:pytest.fail('Should use SQL, not model'))
    profile={}
    for q,expected in [('Tư vấn laptop khoảng 20 triệu','Office 15'),('Con đầu giá bao nhiêu?','Office 15'),('Con thứ hai thì sao?','Gamer G5')]:
        result=answer(q,'customer',profile,db,date(2026,11,20));profile=result['profile']
        assert expected in result['answer']


def test_budget_change_is_sql_and_does_not_cross_sessions(db,monkeypatch):
    monkeypatch.setattr('shopbot.grounded_rag.chat',lambda *a,**k:pytest.fail('Should use SQL'))
    result=answer('Tư vấn laptop khoảng 20 triệu','customer',{},db,date(2026,11,20))
    changed=answer('Hạ xuống 14 triệu thôi nhé','customer',result['profile'],db,date(2026,11,20))
    assert [r['name'] for r in changed['rows']]==['Slim 14']
    assert not {}.get('customer_advice')
