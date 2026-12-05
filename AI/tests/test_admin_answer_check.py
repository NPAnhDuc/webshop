import json

from shopbot.admin_answer_check import answer_numbers, untraced_numbers

RESULT = json.dumps(dict(tool='admin.sales.kpi_summary', current=dict(revenue=609442000, gross_profit=79845000, orders=65),
                         rules=[dict(confidence=0.2181, lift=3.3671)], silhouette=0.387))


def test_numbers_copied_in_vietnamese_formats_are_traced():
    answer = ('Doanh thu tháng 2/2026 là 609.442.000 đồng, lãi gộp 79.845.000đ (khoảng 609,4 triệu), 65 đơn. '
              'Độ tin cậy 21,8%, lift 3,37, silhouette 0,387.')
    assert untraced_numbers(answer, [RESULT], 'KPI tháng 2/2026') == []


def test_invented_figures_are_flagged():
    answer = 'Doanh thu 700.000.000 đồng, biên lãi 13,1%, tăng 1,2 tỷ so với kỳ trước.'
    assert untraced_numbers(answer, [RESULT]) == ['700.000.000', '13,1%', '1,2 tỷ']


def test_dates_years_labels_and_question_numbers_are_not_figures():
    answer = '1. Kỳ 2026-02-01 đến 01/03/2026, quý 3 năm 2026, cụm 4, top 5 SKU, K=6, tháng 11.'
    assert answer_numbers(answer, 'top 5 SKU') == []


def test_rounding_must_match_the_shown_precision():
    assert untraced_numbers('Doanh thu 609 triệu', [RESULT]) == []
    assert untraced_numbers('Doanh thu 611 triệu', [RESULT]) == ['611 triệu']


def test_dot_decimals_and_truncation_trace():
    assert untraced_numbers('silhouette 0.387, support 0.029, lift 2.69, confidence 0.361', [RESULT + json.dumps(dict(s=0.0292, c=0.3611, l=2.6987))]) == []
