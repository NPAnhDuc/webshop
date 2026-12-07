"""Task 103: a desktop build from the shop's parts, within budget, every part checked to fit."""
from datetime import date
from pathlib import Path

import pytest

from shopbot import pc_build
from shopbot.customer_integrity import check_customer_answer
from shopbot.grounded_rag import answer
from shopbot.pc_build import best_build, build_request, suggest

DB = Path(__file__).resolve().parents[1] / 'data/business_sql/scenario_v1/shop.sqlite'
TODAY = date(2026, 12, 7)


def ask(question, profile=None):
    return answer(question, 'customer', profile if profile is not None else {}, DB, TODAY,
                  model=lambda *a: pytest.fail('no model call'))


def test_the_owners_question_gets_a_build_not_an_article():
    out = suggest('lên cho tau cấu hình máy tính dưới 50 triệu chơi được game mượt', DB)
    text = out['answer']
    assert text.startswith('Cấu hình gợi ý (chơi game') and 'Photoshop' not in text
    assert 'Card đồ họa: MSI RTX 4070 Ti SUPER 16G VENTUS 3X BLACK OC – 14.490.000đ' in text  # strongest, not priciest
    assert sum(r['price'] for r in out['rows']) < 50_000_000 and len(out['rows']) == 7
    assert 'socket AM5' in text and 'nguồn 750W đủ cho card' in text and 'tản nhiệt CPU' in text


@pytest.mark.parametrize('use', ['gaming', 'creative', 'office'])
def test_every_build_fits_and_stays_within_budget(use):
    parts = pc_build._parts(DB)
    built = 0
    for ceiling in range(15_000_000, 90_000_001, 2_500_000):
        build = best_build(parts, use, ceiling)
        if build is None:
            continue
        built += 1
        cpu, board, ram, card, psu, case = (build[k] for k in ('cpu', 'motherboard', 'memory', 'video-card', 'power-supply', 'case'))
        assert sum(v['price'] for v in build.values() if v) <= ceiling
        assert cpu['socket'] == board['socket'] and ram['ddr'] == board['ddr'] and board['form'] in case['fits']
        assert psu['watts'] >= (card['watts'] if card else pc_build.PSU_NO_CARD)
        assert card or cpu['graphics']
        if use == 'gaming':
            assert card
    assert built >= 25


@pytest.mark.parametrize('question,expected', [
    ('Ráp máy văn phòng dưới 20 triệu', ('office', 19_999_999)),
    ('Lắp bộ PC đồ họa tối đa 35 triệu', ('creative', 35_000_000)),
    ('Build PC gaming 30 triệu', ('gaming', 30_000_000)),
    ('build pc chơi game từ 30 đến 40 triệu', ('gaming', 40_000_000)),
    ('lắp máy tính chơi game 30.000.000đ', ('gaming', 30_000_000)),
    ('PC chơi game tầm 25 triệu', ('gaming', 25_000_000)),
    ('build pc trên 30 triệu', (None, None)),
    ('build pc chơi game', ('gaming', None)),
])
def test_use_and_budget_are_read_from_the_question(question, expected):
    assert build_request(question) == expected


@pytest.mark.parametrize('question', [
    'laptop cấu hình chơi game 25 triệu', 'Laptop văn phòng dưới 20 triệu', 'cấu hình Dell Latitude 3430 thế nào',
    'Tư vấn chuột dưới 500 nghìn', 'chuột gaming cho PC dưới 1 triệu', 'máy bán chạy nhất dưới 20 triệu',
    'card đồ họa cho PC dưới 15 triệu', 'case PC nào dưới 2 triệu', 'Tai nghe này dùng cho PC được không?',
    'nguồn cho PC 750W giá bao nhiêu', 'So sánh RTX 4060 Ti và RTX 4070 Ti SUPER cho PC',
    'hủy đơn hàng PC của tôi', 'đơn hàng build PC giao chưa', 'Tư vấn màn hình 4K dưới 10 triệu'])
def test_other_questions_are_not_taken_for_a_build(question):
    assert build_request(question) is None


@pytest.mark.parametrize('question,category', [('chuột gaming cho PC dưới 1 triệu', 'mouse'),
                                               ('card đồ họa cho PC dưới 15 triệu', 'video-card'),
                                               ('Laptop văn phòng dưới 20 triệu', 'laptop')])
def test_a_product_with_an_upper_budget_is_a_catalog_pick(question, category):
    # Without "tư vấn/gợi ý" these reached the model, which offered laptops for a mouse question.
    result = ask(question)
    assert result['rag']['method'] == 'deterministic catalog filter' and result['rows']
    assert any(category in t for t in result['trace'])


def test_too_small_a_budget_names_the_cheapest_builds():
    unnamed = suggest('build pc 15 triệu', DB)
    assert unnamed['rows'] == [] and '16.220.000đ (văn phòng, không card rời); 22.800.000đ (chơi game)' in unnamed['answer']
    gaming = suggest('build pc chơi game 20 triệu', DB)
    assert 'Bộ rẻ nhất ráp được hiện là 22.800.000đ (chơi game).' in gaming['answer']
    # No use named, too little for a gaming build, enough for an office one.
    office = suggest('build pc 20 triệu', DB)
    assert office['answer'].startswith('Bạn chưa nêu nhu cầu') and 'Không lắp card đồ họa rời' in office['answer']


@pytest.mark.parametrize('question', ['Build PC gaming 30 triệu', 'lên cho tau cấu hình máy tính dưới 50 triệu chơi được game mượt'])
def test_customer_chat_answers_a_build_without_the_model(question):
    result = ask(question, {'customer_choices': ['Dell Latitude 3430']})
    assert result['answer'].startswith('Cấu hình gợi ý') and result['basic_action'] == 'answer'
    assert len(result['rows']) == 7 and result['rag']['method'] == 'deterministic desktop build'
    assert sum(r['price'] for r in result['rows']) <= 50_000_000
    # A build is not a list of laptops to pick from: "con đầu tiên" must not point at it.
    assert 'customer_choices' not in result['profile']


def test_the_money_check_passes_the_build_and_blocks_an_altered_total():
    question = 'Build PC gaming 30 triệu'
    result = ask(question)
    assert not check_customer_answer(question, result, result['answer'])['blocked']
    total = 'tổng ' + pc_build.vnd(sum(r['price'] for r in result['rows']))
    altered = result['answer'].replace(total, 'tổng 27.990.000đ')
    assert altered != result['answer'] and check_customer_answer(question, result, altered)['blocked']


def test_a_budget_given_after_the_bot_asks_continues_the_build():
    profile = {'customer_selected': 'Dell Latitude 3430'}
    first = ask('build pc chơi game', profile)
    assert first['basic_action'] == 'clarify' and first['profile']['customer_selected'] == 'Dell Latitude 3430'
    second = ask('50 triệu', first['profile'])
    assert second['answer'].startswith('Cấu hình gợi ý (chơi game') and len(second['rows']) == 7
    # The remembered request lasts one turn only.
    assert 'pc_build_pending' not in second['profile']
