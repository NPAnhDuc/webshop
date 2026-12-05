from shopbot.budget_advice import request


def test_resolution_words_are_not_money():
    assert request('Tư vấn màn hình 4K dưới 10 triệu')[0:2] == ('monitor', 'màn hình')
    assert request('Tư vấn màn hình 4K dưới 10 triệu')[4] == 10_000_000
    assert request('tư vấn laptop 2k dưới 30 triệu')[4] == 30_000_000


def test_thousands_units_still_read_as_money():
    assert request('tư vấn chuột dưới 300k')[4] == 300_000
    assert request('tư vấn chuột dưới 300 nghìn')[4] == 300_000
