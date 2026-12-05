"""Fail closed on unsupported customer-facing quantities, not a semantic verifier.

Checks selected evidence, source-owned units, SQL product-price bindings and
known measurement qualifiers. It never repairs a number by guessing digits.
"""
from decimal import Decimal,InvalidOperation
import re
from .customer_actions import plain,promised_operation,refusal

MONEY=re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)*)\s*(triệu|nghìn|ngàn|đồng|vnd|đ|tr|k)(?!\w)',re.I)
QUANTITY=re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)*)\s*(GB|TB|MHz|GHz|Hz|Wh|W|kg|giờ|phút|tháng|ngày|%)(?!\w)',re.I)
FALLBACK='Mình chưa xác minh được thông tin này từ dữ liệu hiện có nên chưa thể đưa ra con số chắc chắn. Bạn có thể hỏi lại một sản phẩm hoặc một thông số cụ thể nhé.'


def amount(raw):
    if re.fullmatch(r'\d{1,3}(?:[.,]\d{3})+',raw):raw=raw.replace('.','').replace(',','')
    else:raw=raw.replace(',','.')
    try:return Decimal(raw)
    except InvalidOperation:return None


def money_values(text):
    multipliers={'triệu':1000000,'tr':1000000,'nghìn':1000,'ngàn':1000,'k':1000}
    values=set()
    for m in MONEY.finditer(text):
        value=amount(m[1])
        if value is not None:values.add(value*multipliers.get(m[2].casefold(),1))
    # Bare amounts immediately labelled as a price also need proof.
    for m in re.finditer(r'\bgia\s*[:=]?\s*(\d+(?:[.,]\d+)*)(?![\w.,])',plain(text)):
        suffix=plain(text)[m.end():].lstrip()
        if re.match(r'(?:trieu|tr|nghin|ngan|k)\b',suffix):continue
        value=amount(m[1])
        if value is not None:values.add(value)
    return values


def quantities(text):
    units={'ghz':('hz',1000000000),'mhz':('hz',1000000),'gio':('phut',60)}
    values=set()
    for m in QUANTITY.finditer(text):
        value=amount(m[1]);unit=plain(m[2]).casefold()
        if value is None:continue
        unit,multiplier=units.get(unit,(unit,1))
        values.add((value*multiplier,unit))
    return values


def selected_proof(result):
    proofs=[]
    rag=result.get('rag') if isinstance(result.get('rag'),dict) else {}
    for claim in rag.get('claims',[]) or []:
        if not isinstance(claim,dict):continue
        for e in claim.get('evidence',[]) or []:
            if not isinstance(e,dict):continue
            if isinstance(e.get('quote'),str):proofs.append(e['quote'])
            for quote in e.get('quotes',[]) or []:
                if isinstance(quote,str):proofs.append(quote)
    if not proofs:
        proofs=[s['text'] for s in result.get('sources',[]) or [] if isinstance(s,dict) and isinstance(s.get('text'),str)]
    return proofs


def measurement_conditions(text,proofs):
    written=plain(text)
    durations={value for value,unit in quantities(text) if unit in {'gio','phut'}}
    if not durations:return []
    # A stated inability to guarantee is not an unconditional measurement claim.
    if re.search(r'(?:chua|khong).{0,25}(?:cam ket|bao dam|khang dinh)',written):return []
    reasons=[]
    for proof in proofs:
        for sentence in re.split(r'(?<=[.!?])\s+|\n+',proof):
            q=plain(sentence)
            if not durations & {n for n,u in quantities(sentence) if u in {'gio','phut'}}:continue
            if re.search(r'\b(?:offline|ngoai tuyen)\b',q) and not re.search(r'\b(?:offline|ngoai tuyen|khong ket noi mang)\b',written):
                reasons.append('measurement_offline_condition_missing')
            if re.search(r'\b(?:online|truc tuyen|wifi|wi-fi)\b',q) and not re.search(r'\b(?:online|truc tuyen|wifi|wi-fi)\b',written):
                reasons.append('measurement_online_condition_missing')
            if ('do sang' in q or 'brightness' in q) and not ('do sang' in written or 'brightness' in written):
                reasons.append('measurement_brightness_condition_missing')
            if re.search(r'\b(?:len den|toi da|up to)\b',q) and not re.search(r'\b(?:len den|toi da|up to|tham khao)\b',written):
                reasons.append('measurement_upper_bound_missing')
    return reasons


def check_customer_answer(question,result,text):
    operation=promised_operation(text)
    if operation:return dict(text=refusal(operation),blocked=True,reasons=['unsupported_action_claim'],operation=operation)
    proofs=selected_proof(result);proof='\n'.join(proofs)
    allowed=money_values(proof)
    rows=[r for r in result.get('rows',[]) or [] if isinstance(r,dict)]
    for row in rows:
        if isinstance(row.get('price'),(int,float)) and not isinstance(row['price'],bool):allowed.add(Decimal(str(row['price'])))
    method=(result.get('rag') or {}).get('method','')
    if method=='deterministic catalog filter':
        from .budget_advice import request
        budget=request(result.get('catalog_question') or question)
        if budget:
            value=Decimal(budget[4]);allowed.add(value)
            allowed.update(abs(Decimal(str(r['price']))-value) for r in rows if isinstance(r.get('price'),(int,float)))
    # Acknowledging the buyer's own budget is allowed; it cannot prove a price.
    mentioned=money_values(text);unproved=mentioned-allowed
    if unproved and money_values(question):
        for m in MONEY.finditer(text):
            prefix=plain(text[max(0,m.start()-40):m.start()])
            if re.search(r'(?:ngan sach|muc|toi da|duoi|tam|khoang|chi)\s*$',prefix):
                value=next(iter(money_values(m[0])),None)
                if value in money_values(question):unproved.discard(value)
    reasons=[]
    if unproved:reasons.append('money_without_selected_evidence')
    for row in rows:
        if not isinstance(row.get('name'),str) or not isinstance(row.get('price'),(int,float)):continue
        # Bind a displayed product price to that row, not another product's price.
        pattern=re.compile(re.escape(row['name'])+r'\s*(?:[:–—-]\s*)?(?:có\s+)?(?:giá\s*[:=]?\s*)?(\d+(?:[.,]\d+)*\s*(?:triệu|nghìn|ngàn|đồng|vnd|đ|tr|k))(?!\w)',re.I)
        for match in pattern.finditer(text):
            if money_values(match[1])!={Decimal(str(row['price']))}:reasons.append('product_price_mismatch')
    proof_quantities=quantities(proof)
    if quantities(text)-proof_quantities:reasons.append('quantity_without_selected_evidence')
    reasons+=measurement_conditions(text,proofs)
    if reasons:return dict(text=FALLBACK,blocked=True,reasons=sorted(set(reasons)))
    return dict(text=text,blocked=False,reasons=[])
