"""Bounded customer references; remembers requests and catalog identities, never facts."""
import re
from .retrieval import normalize
from .budget_advice import request, MONEY, money, money_matches, CATEGORIES, ASKS_FOR_PICK

ORDINAL=re.compile(r'\b(?:con|may|mau|san pham)\s+(?:thu\s+)?(dau tien|dau|nhat|mot|hai|ba|1|2|3)\b')
REFERENCE=re.compile(r'\b(?:con|may|mau|san pham)\s+(?:do|nay|vua noi)\b')
LABELS={category:label for category,_,label in CATEGORIES}
PREFERENCES={'light':'ưu tiên nhẹ','screen':'màn hình đẹp','gaming':'chơi game','office':'văn phòng',
             '2k':'2K','4k':'4K','8k':'8K'}


def category_of(q):
    for category,pattern,_ in CATEGORIES:
        if re.search(pattern,q):return category
    return None


def canonical(state):
    bound={'toi da':'tối đa','duoi':'dưới','tren':'trên','tu':'từ','hon':'hơn','nho hon':'dưới',
           'khong qua':'tối đa','khong vuot qua':'tối đa'}.get(state['bound'],'khoảng')
    return f"Tư vấn {LABELS[state['category']]} {bound} {state['budget']/1000:g} nghìn "+' '.join(PREFERENCES[k] for k in state['preferences'])


def prepare(question,profile):
    """Return (resolved question, optional clarification). Admin never calls this."""
    q=normalize(question)
    if re.search(r'\b(?:doi chu de|chuyen chu de|hoi chuyen khac|bo qua viec chon|chuyen sang|doi sang)\b',q):
        for key in ('customer_advice','customer_choices','customer_selected','rag_product_subject','customer_policy','customer_last_lookup'):
            profile.pop(key,None)
    state=profile.get('customer_advice')
    # An explicit policy topic ends product advice, rather than inheriting its budget.
    policy=re.search(r'\b(?:giao hang|van chuyen|bao hanh|doi tra|tra gop|thanh toan)\b',q)
    if policy:
        for key in ('customer_advice','customer_choices','customer_selected','rag_product_subject'):
            profile.pop(key,None)
        profile['customer_policy']='giao hàng về tỉnh' if re.search(r'\b(?:giao hang|van chuyen)\b',q) else ''
        return question,None
    if profile.get('customer_policy') and re.fullmatch(r'(?:vay |the |con )?(?:mat |trong |khoang )?(?:may ngay|bao lau|bao nhieu ngay)(?:\s+\w+){0,3}[?.! ]*',q):
        return profile['customer_policy']+': '+question,None
    selected=profile.get('customer_selected')
    choices=profile.get('customer_choices',[])
    if not choices and re.search(r'\b(?:2|hai)\s+(?:con\s+)?(?:may|laptop|mau|san pham)\b',q) and re.search(r'\b(?:vua gui|vua goi y|nay|do)\b',q):
        return question,'Mình chưa xác định được hai mẫu bạn đang nhắc tới. Bạn gửi tên hai sản phẩm để mình so sánh nhé.'
    if state and state.get('budget') is None:
        if re.search(r'\b(?:chua ro|chua biet|chua chot|tam trung)\b',q):
            profile['customer_budget_unknown']=True
            return question,'Chưa chốt ngân sách cũng được. Bạn dùng phần mềm nào và tác vụ thường làm là gì? Mình sẽ tư vấn cấu hình trước, rồi nêu giá khi chọn mẫu cụ thể.'
        if re.search(r'\b(?:khong|ko|k)\s+(?:can\s+)?(?:choi game|gaming)\b',q):
            state=dict(state,preferences=[x for x in state['preferences'] if x!='gaming'])
            profile['customer_advice']=state
            return question,'Mình ghi nhận bạn không chơi game, nên không ưu tiên card đồ họa rời chỉ vì cấu hình cao. Bạn dùng phần mềm hoặc giả lập nào, thường mở bao nhiêu phiên cùng lúc?'
        if profile.get('customer_budget_unknown') and re.search(r'\b(?:tu van|mau tot|mau nao)\b',q):
            return question,'Mình sẽ tư vấn theo nhu cầu trước. Bạn cho mình tên phần mềm và tác vụ thường làm nhé; khi chọn mẫu cụ thể mình sẽ nêu giá để bạn cân nhắc.'
        if re.search(r'\buu tien\b',q) and re.search(r'\b(?:ram|chip|cpu)\b',q):
            return question,'Mình ghi nhận ưu tiên CPU và RAM. Bạn dùng phần mềm hoặc giả lập nào, thường chạy bao nhiêu tác vụ cùng lúc? Cần biết nhu cầu này trước khi chọn cấu hình cụ thể.'
    ordinals=list(ORDINAL.finditer(q))
    if ordinals:
        indices={'dau tien':0,'dau':0,'nhat':0,'mot':0,'1':0,'hai':1,'2':1,'ba':2,'3':2}
        if any(indices[m[1]]>=len(choices) for m in ordinals):return question,'Bạn muốn hỏi mẫu nào? Bạn gửi tên sản phẩm giúp mình nhé.'
        selected=choices[indices[ordinals[0][1]]]
        if len(ordinals)==1:
            profile['customer_selected']=selected;profile['rag_product_subject']=selected
        else:
            profile.pop('customer_selected',None);profile.pop('rag_product_subject',None)
        # Normalization enables unaccented customer shorthand without rewriting model names.
        resolved=ORDINAL.sub(lambda m:choices[indices[m[1]]],q)
        if len(ordinals)==1 and re.fullmatch(r'.*\bthi sao[?.! ]*',q) and profile.get('customer_last_lookup'):
            resolved=profile['customer_last_lookup']+' '+selected
        return resolved,None
    if REFERENCE.search(q):
        if not selected and len(choices)==1:selected=choices[0]
        if selected:
            profile['rag_product_subject']=selected
            return REFERENCE.sub(lambda _:selected,q),None
        if choices:return question,'Bạn đang hỏi mẫu nào trong các mẫu vừa gợi ý? Bạn cho mình tên hoặc thứ tự nhé.'
    category=category_of(q)
    found=money_matches(q)
    parsed=request(question)
    original_pick=parsed is not None
    if not parsed and category and len(found)==1 and re.search(r'\b(?:chuyen sang|doi sang|thoi|tu van|tim|muon|mua)\b',q):
        parsed=request('Tư vấn '+question)
    if parsed:
        preferences=[]
        if re.search(r'\b(?:nhe|di chuyen|mang di)\b',q):preferences.append('light')
        if re.search(r'\b(?:man hinh dep|man dep|hien thi dep)\b',q):preferences.append('screen')
        if re.search(r'\b(?:van phong|hoc tap|hoc online|ke toan)\b',q):preferences.append('office')
        resolution=re.search(r'\b([248])k\b',q)
        if resolution:preferences.append(resolution[1]+'k')
        if re.search(r'\b(?:choi game|gaming)\b',q) and not re.search(r'\b(?:khong|ko|k)\s+(?:can\s+)?(?:choi game|gaming)\b',q):preferences.append('gaming')
        state=dict(category=parsed[0],budget=parsed[4],bound=parsed[5],preferences=preferences)
        if re.search(r'\b(?:kich khung|khong co them|khong vuot|khong qua)\b',q):state['bound']='toi da'
        profile['customer_advice']=state
        profile.pop('customer_budget_unknown',None)
        profile.pop('customer_policy',None)
        needs_rewrite=not original_pick or state['bound']!=parsed[5] or bool(re.search(r'\b(?:khong|ko|k)\s+(?:can\s+)?(?:choi game|gaming)\b',q))
        return canonical(state) if needs_rewrite else question,None
    # Missing budget: ask one concrete question and retain only the named category.
    buying=re.search(r'\b(?:tu van|goi y|muon (?:mua|tim)|can (?:mua|tim)|tim giup|tim dum|tim laptop|mua laptop)\b',q)
    named_code=re.search(r'\b[a-z]+[a-z0-9-]*\d[a-z0-9-]*\b',q)
    if category and buying and not found and not named_code:
        profile['customer_advice']=dict(category=category,budget=None,bound='',preferences=[])
        profile.pop('customer_selected',None);profile.pop('customer_choices',None)
        return question,f'Bạn dự tính khoảng bao nhiêu tiền cho {LABELS[category]}?'
    if state and (category is None or category==state['category']):
        updated=dict(state,preferences=list(state['preferences']))
        changed=False
        if len(found)==1 and (len(q)<100 or re.search(r'\b(?:ha|giam|tang|ngan sach|chi|toi da|tam|khoang)\b',q)):
            updated['budget']=money(found[0]);updated['bound']=found[0]['bound'] or state['bound'];changed=True
            if re.match(r'\s*(?:thoi|la kich|khong co them)\b',q[found[0].end():]):updated['bound']='toi da'
        if re.search(r'\b(?:khong vuot|khong qua|toi da|khong co them)\b',q):updated['bound']='toi da';changed=True
        if re.search(r'\b(?:re hon|gia thap hon)\b',q) and updated['budget']:
            updated['bound']='duoi';changed=True
        for preference,pattern in [('light',r'\b(?:uu tien nhe|mong nhe|mang di|nhe hon)\b'),('screen',r'\b(?:man hinh dep|man dep)\b'),('gaming',r'\b(?:choi game|gaming)\b')]:
            if re.search(pattern,q):
                if preference not in updated['preferences']:updated['preferences'].append(preference)
                changed=True
        if re.search(r'\b(?:khong|ko|k)\s+(?:can\s+)?(?:choi game|gaming)\b',q):
            updated['preferences']=[p for p in updated['preferences'] if p!='gaming'];changed=True
        if changed and updated['budget'] and 10000<=updated['budget']<=200000000:
            profile['customer_advice']=updated
            return canonical(updated),None
    return question,None


def remember(profile,rows,question,*,recommendations=False):
    names=[r['name'] for r in rows if isinstance(r,dict) and isinstance(r.get('name'),str)]
    if recommendations:
        profile['customer_choices']=names[:3]
        profile.pop('customer_selected',None)
        profile.pop('rag_product_subject',None)
    if len(names)==1:
        profile['customer_selected']=names[0];profile['rag_product_subject']=names[0]
    q=normalize(question)
    if re.search(r'\bgia\b',q):profile['customer_last_lookup']='Giá'
    elif re.search(r'\bcon hang\b',q):profile['customer_last_lookup']='Còn hàng'
