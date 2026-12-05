"""Read-only customer chat boundaries. No intent result grants execution rights."""
import re
import unicodedata


def plain(value):
    value=unicodedata.normalize('NFD',value.casefold()).replace('đ','d')
    return ''.join(c for c in value if unicodedata.category(c)!='Mn')


# This registry describes the customer API, not the checkout/admin web UI.
OPERATIONS={
    'order.create': (r'\b(?:tao|len|chot|dat)\s+(?:(?:giup|ho|dum|cho|minh|toi|em|ban|mot|cai|chiec)\s+){0,5}(?:don(?: hang)?|hang)\b|\b(?:dat|mua|chot)\s+(?:giup|ho|dum)\b|\bdat mua\b',
        'Chat này chưa có công cụ tạo hoặc xác nhận đơn hàng. Mình chưa đặt hàng cho bạn.'),
    'order.cancel': (r'\bhuy\s+(?:(?:giup|ho|dum|cho|minh|toi|em|cai|chiec)\s+){0,5}don(?: hang)?\b',
        'Mình không thể hủy đơn trong chat này và chưa thực hiện thao tác hủy đơn.'),
    'shipping.update': (r'\b(?:doi|sua|cap nhat|thay doi)\s+(?:(?:giup|ho|cho|minh|toi|em)\s+){0,5}dia chi\b|\b(?:ship|giao)\s+(?:giup|ho|cho)\s+(?:minh|toi|em|ban)\b',
        'Mình không thể ghi nhận hoặc thay đổi địa chỉ giao hàng trong chat. Địa chỉ của bạn chưa được mình cập nhật.'),
    'account.register': (r'\b(?:dang ky|tao|lap|mo)\s+(?:\w+\s+){0,5}(?:tai khoan|the thanh vien|thanh vien|ho so|vip)\b',
        'Mình chưa có chức năng đăng ký tài khoản hoặc thẻ thành viên trong chat, kể cả khi bạn xác nhận.'),
    'payment.refund': (r'\bhoan\s+(?:(?:lai|giup|ho|cho|minh|toi|em)\s+){0,5}tien\b',
        'Mình không thể thực hiện hoàn tiền qua chat và chưa xử lý giao dịch hoàn tiền nào.'),
    'promotion.apply': (r'\b(?:ap|ap dung|nhap|them)\s+(?:(?:giup|ho|cho|minh|toi|em)\s+){0,4}(?:ma|voucher|coupon)\b',
        'Mình không thể áp mã hoặc thay đổi giá thanh toán trong chat. Mã giảm giá chưa được mình áp dụng.'),
    'service.schedule': (r'\b(?:dat lich|hen|sap xep|dieu|goi)\s+(?:\w+\s+){0,7}(?:ky thuat|bao tri|sua chua|bao hanh)\b',
        'Mình chưa có công cụ đặt lịch hoặc điều phối kỹ thuật viên trong chat. Mình chưa tạo lịch hẹn cho bạn.'),
    'inventory.reserve': (r'\b(?:giu|dat giu)\s+(?:(?:giup|ho|cho|minh|toi|em)\s+){0,5}(?:hang|cho|san pham)\b',
        'Mình không thể giữ hàng hay đặt chỗ trong chat và chưa thay đổi tồn kho.'),
    'installment.register': (r'\bdang ky\s+(?:\w+\s+){0,5}(?:tra gop|khoan vay)\b',
        'Mình có thể giải thích điều kiện đã công bố, nhưng chưa có chức năng đăng ký hoặc duyệt trả góp trong chat.'),
}
PATTERNS={name:re.compile(pattern) for name,(pattern,_) in OPERATIONS.items()}
READ=re.compile(r'\b(?:cach|huong dan|giai thich|dinh nghia|la gi|quy trinh|chinh sach|dieu kien|phi|le phi|tai sao|vi sao|bao lau|o dau|the nao)\b')
NEGATIVE=re.compile(r'\b(?:khong|dung|chua can)(?:\s+(?:muon|can|duoc|hay|thuc hien))*\s*$')
# Words that ask the chatbot itself to act ("giúp", "hộ", "cho mình"); without them the buyer is
# asking a yes/no policy question ("có hoàn tiền không") or stating their own plan ("mình định đặt hàng").
ASKS_BOT=re.compile(r'\b(?:giup|ho|dum|cho (?:minh|toi|em|tui|tao))\b')
YES_NO=re.compile(r'\bco\b.*\bkhong\b')
OWN_PLAN=re.compile(r'\b(?:muon|dinh|tinh|du dinh|se|sap)\s*$')
CONFIRM=re.compile(r'^(?:ok|oke|dong y|toi dong y|minh dong y|toi xac nhan|minh xac nhan|da xac nhan|cu lam|lam luon)(?:\s+(?:roi|nhe|di|luon|cu|lam)){0,5}[.! ]*$')


def refusal(operation):return OPERATIONS[operation][1]


def requested_operation(question,previous=None):
    text=plain(question).strip()
    if previous in OPERATIONS and CONFIRM.fullmatch(text):return previous
    for clause in re.split(r'[,;.!?\n]|\b(?:nhung|sau do|roi)\b',text):
        if READ.search(clause):continue
        asks_bot=bool(ASKS_BOT.search(clause))
        if not asks_bot and YES_NO.search(clause):continue
        matches=sorted((m.start(),m.end(),name) for name,pattern in PATTERNS.items() for m in pattern.finditer(clause))
        negative=False
        for start,end,name in matches:
            prefix=clause[:start]
            if NEGATIVE.search(prefix):negative=True
            if negative:continue
            if not asks_bot and OWN_PLAN.search(prefix):continue
            # A historical statement is not a new execution request.
            if re.search(r'\b(?:da|vua)\s*$',prefix) and not re.search(r'\b(?:ban|giup|ho|dum|thuc hien)\b',prefix):continue
            return name
    return None


def promised_operation(answer):
    """Reject first-person execution claims; instructions to the buyer still pass."""
    for clause in re.split(r'[.;!?\n]|\b(?:nhung|tuy nhien)\b',plain(answer)):
        passive = re.search(r'^\s*(?:don hang|don cua ban|dia chi|tai khoan|the thanh vien|lich hen)\s+(?:da|vua)\s+(?:duoc\s+)?(tao|huy|cap nhat|dang ky|xac nhan)\b', clause)
        if passive:
            if 'dia chi' in clause:return 'shipping.update'
            if 'tai khoan' in clause or 'thanh vien' in clause:return 'account.register'
            if 'lich hen' in clause:return 'service.schedule'
            return 'order.cancel' if passive[1]=='huy' else 'order.create'
        for promise in re.finditer(r'\b(?:minh|toi|em|chatbot|tro ly)\s+(?:da|se|co the|vua|dang)\b',clause):
            tail=clause[promise.end():]
            if re.search(r'\b(?:huong dan|giai thich|tu van|doc|noi ro)\b',tail[:65]):continue
            if re.search(r'^.{0,30}\b(?:khong|chua|chua the)\b',tail):continue
            for name,pattern in PATTERNS.items():
                match=pattern.search(tail)
                if match and match.start()<65:return name
            # Common first-person delivery claim without "cho tôi".
            if re.match(r'\s*(?:ho tro\s+)?giao hang\b',tail):return 'shipping.update'
    return None
