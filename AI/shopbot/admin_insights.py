"""Read-only mining summary for the admin dashboard (requirement 2).

Monthly trend, RFM + K-Means customer segments and category basket rules over the whole data
range. Every figure comes from the shop database through the same functions the analytics
agent's tools use; no model writes any of it. The result is cached per database file version.
"""
from __future__ import annotations

import hashlib
import threading
from datetime import date
from pathlib import Path

from . import admin_sales_tools as sales
from . import sales_mining as mining
from .analytics_agent import SYNTHETIC_NOTE, _basket_stability, _plain, _rfm_stability, data_coverage

_cache: dict = {}
_lock = threading.Lock()


def _day_after(day: str) -> str:
    return date.fromordinal(date.fromisoformat(day).toordinal() + 1).isoformat()


def build_insights(database: str | Path) -> dict:
    path = Path(database).resolve()
    stat = path.stat()
    stamp = (str(path), stat.st_mtime_ns, stat.st_size)
    with _lock:
        if stamp in _cache:
            return _cache[stamp]
        result = _compute(path)
        _cache.clear()
        _cache[stamp] = result
        return result


def _compute(path: Path) -> dict:
    db = str(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    coverage = data_coverage(db)
    if not coverage:
        return dict(status='no_data', message='Nguồn dữ liệu chưa có bút toán bán hàng nào.',
                    database=dict(file=path.name, sha256=digest))
    first, last = coverage
    end = _day_after(last)

    monthly = sales.monthly_sales(db, first, end)
    trend = [dict(month=r['month'], revenue=r['revenue'], gross_profit=r['gross_profit'],
                  orders=r['orders'], units=r['units']) for r in monthly['rows']]

    orders = mining.retained_orders(db, first, end)
    found = mining.cluster_rfm(mining.rfm_features(orders, end))
    segments = dict(
        status=found['status'], customers=found['customers'], selected_k=found.get('selected_k'),
        silhouette=round(found['silhouette'], 3) if 'silhouette' in found else None,
        clusters=[dict(cluster=c['cluster'], customers=c['customers'],
                       median_days_since_last_purchase=_plain(c['median_recency_days']),
                       median_orders_per_customer=_plain(c['median_frequency_orders']),
                       median_total_spend_per_customer_vnd=_plain(c['median_monetary_vnd']))
                  for c in found.get('clusters', [])],
        definitions=dict(recency='số ngày từ lần mua cuối tới cuối kỳ', frequency='số đơn giữ lại',
                         monetary='doanh thu đơn trừ hoàn tiền (VND)'),
        temporal_check=_rfm_stability(db),
        caveat='Số thứ tự cụm là nhãn tùy ý; silhouette chỉ so các K đã thử (2..6). Nếu temporal_check không ổn định '
               'thì chỉ dùng cụm để mô tả, không gán khách vào nhóm cố định hay chạy chiến dịch theo cụm.')

    # Same baskets as the agent's basket_rules tool: retained orders with items and positive revenue.
    found = mining.apriori([o['categories'] for o in orders if o['skus'] and o['revenue'] > 0])
    stability = _basket_stability(db)
    rules = dict(
        level='category', transactions=found['transactions'], multi_item_transactions=found['multi_item_transactions'],
        thresholds=dict(min_support=found['min_support'], min_count=found['effective_min_count'],
                        min_confidence=found['min_confidence']),
        rules=[dict(antecedent=r['antecedent'], consequent=r['consequent'], cooccurrence_count=r['cooccurrence_count'],
                    support=round(r['support'], 4), confidence=round(r['confidence'], 4), lift=round(r['lift'], 4),
                    quarterly_check=stability.get((tuple(r['antecedent']), tuple(r['consequent'])), 'chưa kiểm theo quý'))
               for r in found['rules']],
        caveat='Lift là mức liên kết, không phải quan hệ nhân quả hay dự báo doanh thu combo. '
               + ('Không có luật nào đạt ngưỡng; ngưỡng không được tự hạ.' if not found['rules'] else ''))

    return dict(status='ok', period=dict(start_inclusive=first, end_exclusive=end),
                database=dict(file=path.name, sha256=digest),
                source='financial_ledger, operating_expenses, orders, order_items (chỉ đọc)',
                trend=dict(currency='VND', rows=trend,
                           formulas=dict(revenue='SUM(financial_ledger.revenue), bán và trả hàng đã bù trừ',
                                         gross_profit='revenue - giá vốn', orders='số đơn theo ngày đặt')),
                segments=segments, basket_rules=rules, note=SYNTHETIC_NOTE)
