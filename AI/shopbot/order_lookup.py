"""Order status for a customer who gives an order code and the phone number used to order.

Calls the storefront's existing lookup API (`/api/orders/lookup`, the same check the web's
"Tra cứu đơn hàng" form uses). The reply never shows the address, the full phone number or
the customer's name; the phone number is not kept in the chat session, only a pending code.
"""
import json
import re
from datetime import datetime
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from .retrieval import normalize

ORDER_CODE = re.compile(r'\b(ORD-\d{4,8}-\d{3,6})\b', re.I)
PHONE = re.compile(r'(?<!\d)(?:\+?84|0)\d{9}(?!\d)')
PENDING_TURNS = 2
# "đơn hàng" or "đơn của mình": a bare "đơn" is also "đơn vị", "đơn giản", "đơn giá".
MY_ORDER = r'\bdon (?:hang|cua (?:minh|toi|em|tui)|(?:minh|toi|em) (?:da |vua )?dat)\b'
ASKS = re.compile(r'\b(?:tra cuu|kiem tra|xem|theo doi|tinh trang|trang thai)\b.{0,25}' + MY_ORDER
                  + r'|' + MY_ORDER + r'.{0,30}\b(?:den dau|o dau|giao chua|toi dau|toi chua|den chua|the nao roi|bao gio (?:den|giao|toi))\b')
STATUS = {'new': 'mới tạo, đang chờ shop xác nhận', 'confirmed': 'đã xác nhận, shop đang chuẩn bị hàng',
          'shipping': 'đang được giao', 'completed': 'đã giao thành công', 'cancelled': 'đã hủy', 'returned': 'đã hoàn trả'}
PAYMENT = {'paid': 'đã thanh toán', 'pending': 'chưa thanh toán', 'refunded': 'đã hoàn tiền'}
ASK_BOTH = ('Bạn gửi giúp mình mã đơn (bắt đầu bằng ORD-, có trong email hoặc trang xác nhận đặt hàng) '
            'và số điện thoại đã dùng khi đặt hàng nhé. '
            'Bạn cũng có thể tra ở mục "Tra cứu đơn hàng" trên web.')
ASK_PHONE = 'Bạn gửi giúp mình số điện thoại đã dùng khi đặt đơn {code} để mình tra nhé.'


def _vnd(n):
    return f'{int(n):,}'.replace(',', '.') + 'đ'


def _fetch(base, code, phone, timeout=4):
    url = base.rstrip('/') + '/api/orders/lookup?' + urlencode({'code': code, 'phone': phone})
    try:
        with urlopen(url, timeout=timeout) as response:
            return json.load(response).get('data')
    except HTTPError as error:
        if error.code in (400, 404):
            return False
        raise


def describe(order):
    """Status, date, items and total only: no name, phone or address."""
    lines = [f"Đơn {order.get('orderCode', '')}: {STATUS.get(order.get('status'), 'đang xử lý')}."]
    try:
        lines.append('Ngày đặt: ' + datetime.fromisoformat(str(order['createdAt']).replace('Z', '+00:00')).strftime('%d/%m/%Y') + '.')
    except (KeyError, ValueError):
        pass
    items = [f"{i.get('productName', 'Sản phẩm')} × {int(i.get('qty', 1))}" for i in order.get('items') or [] if isinstance(i, dict)]
    if items:
        lines.append('Sản phẩm: ' + '; '.join(items) + '.')
    if isinstance(order.get('total'), (int, float)):
        paid = PAYMENT.get(order.get('paymentStatus'))
        lines.append(f"Tổng thanh toán: {_vnd(order['total'])}" + (f' ({paid}).' if paid else '.'))
    return '\n'.join(lines)


def handle(message, profile, *, base, fetch=None):
    """Reply text for an order-status request, or None when the message is not one.

    `profile` keeps only a pending order code between turns, never the phone number."""
    # The code first, then join the digits of what is left: "ORD-2026-1001 0901 234 567", "090-123-4567".
    code_match = ORDER_CODE.search(message)
    rest = ORDER_CODE.sub(' ', message)
    phone_match = PHONE.search(re.sub(r'(?<=\d)[ .\-](?=\d)', '', rest))
    pending = profile.get('_order_code')
    if pending and not code_match:
        turns = profile.get('_order_turns', 0) + 1
        if turns > PENDING_TURNS:
            profile.pop('_order_code', None); profile.pop('_order_turns', None)
            pending = None
        else:
            profile['_order_turns'] = turns
    code = code_match[1].upper() if code_match else pending
    asked = bool(code_match) or bool(ASKS.search(normalize(message)))
    if not asked and not (pending and phone_match):
        return None
    if not code:
        return ASK_BOTH
    if not phone_match:
        profile['_order_code'] = code
        profile['_order_turns'] = 0
        return ASK_PHONE.format(code=code)
    profile.pop('_order_code', None)
    profile.pop('_order_turns', None)
    try:
        order = (fetch or _fetch)(base, code, phone_match[0])
    except Exception:
        return 'Mình chưa tra được đơn lúc này. Bạn thử lại sau ít phút, hoặc dùng mục "Tra cứu đơn hàng" trên web nhé.'
    if not order:
        return f'Mình không tìm thấy đơn {code} khớp với số điện thoại này. Bạn kiểm tra lại mã đơn và số điện thoại giúp mình nhé.'
    return describe(order)
