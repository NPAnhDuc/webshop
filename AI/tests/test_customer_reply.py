from shopbot.customer_reply import customer_reply
from shopbot.budget_advice import NOTE


def budget_result(price=510000):
    return dict(rag=dict(method='deterministic catalog filter'),rows=[dict(name='Mouse A',price=price,stock=2)])


def test_budget_overrun_is_explicit_without_inventing_benefits():
    raw='Trong tầm 425.000đ – 550.000đ, shop có 1 mẫu chuột còn hàng. Xếp theo giá gần ngân sách nhất trước:\n\n1. Mouse A – 510.000đ\n\n'+NOTE
    answer=customer_reply('Tôi có 500 nghìn, tư vấn chuột giúp tôi',budget_result(),raw)
    assert 'Mouse A – 510.000đ' in answer and 'vượt ngân sách 10.000đ' in answer
    assert 'tăng thêm 10.000đ' in answer and 'còn hàng' in answer
    assert '425.000' not in answer and 'Xếp theo' not in answer
    assert 'gaming' not in answer


def test_within_budget_keeps_specs_and_uses_one_direct_suggestion():
    raw='Trong tầm...\n\n1. Laptop A – 19.000.000đ: RAM 16GB; Core i5\n\n'+NOTE
    result=dict(rag=dict(method='deterministic catalog filter'),rows=[dict(name='Laptop A',price=19000000,stock=1)])
    answer=customer_reply('Tư vấn laptop tầm 20 triệu',result,raw)
    assert 'Bạn có thể chọn Laptop A' in answer and 'RAM 16GB; Core i5' in answer
    assert 'vượt ngân sách' not in answer


def test_exceptions_and_conditions_are_not_cut_for_length():
    text='Đổi trong 30 ngày nếu lỗi do nhà sản xuất, kỹ thuật xác nhận, đủ hộp và phụ kiện.\n\nKhông áp dụng hư hỏng do người dùng.'
    assert customer_reply('Đổi trả thế nào?',{},text)==text


def test_no_stock_or_unfamiliar_format_keeps_missing_information():
    text='Không có mẫu trong ngân sách.\n\nMẫu rẻ nhất vẫn vượt ngân sách.'
    assert customer_reply('Tư vấn chuột 500 nghìn',dict(rag=dict(method='deterministic catalog filter'),rows=[]),text)==text
    assert customer_reply('Tư vấn chuột 500 nghìn',budget_result(),text)==text


def test_minimum_price_is_not_misreported_as_an_overrun():
    text='Danh sách\n\n1. Mouse A – 510.000đ'
    answer=customer_reply('Tư vấn chuột từ 500 nghìn',budget_result(),text)
    assert 'vượt ngân sách' not in answer


def test_additional_sold_out_warning_is_preserved():
    text='Trong tầm...\n\n1. Mouse A – 510.000đ\nMouse B hợp tiêu chí hơn nhưng đang hết hàng.\n\n'+NOTE
    answer=customer_reply('Tư vấn chuột tầm 500 nghìn',budget_result(),text)
    assert 'Mouse B hợp tiêu chí hơn nhưng đang hết hàng.' in answer


def test_resolved_budget_followup_still_formats_overrun():
    result=budget_result()
    result['catalog_question']='Tư vấn chuột khoảng 500 nghìn'
    answer=customer_reply('Thôi chuyển sang chuột tầm 500k',result,'Danh sách\n\n1. Mouse A – 510.000đ')
    assert 'vượt ngân sách 10.000đ' in answer
