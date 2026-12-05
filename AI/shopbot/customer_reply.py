"""Small, source-preserving presentation changes for the customer web channel.

No extra generation call, invented product benefits, or arbitrary length cutoff.
The engine answer and its evaluation evidence remain unchanged.
"""
import re
from .budget_advice import NOTE, request, vnd


def customer_reply(question, result, text):
    if not text:
        return text
    # Replace only this exact catalog boilerplate, never policy conditions.
    compact = text.replace(NOTE, 'Bạn kiểm tra lại giá và tồn kho khi đặt mua nhé.')
    if result.get('rag', {}).get('method') != 'deterministic catalog filter':
        return compact
    parsed = request(result.get('catalog_question') or question)
    rows = result.get('rows') or []
    if not parsed or not rows:
        return compact
    budget, bound = parsed[4:6]
    lines = text.splitlines()
    picks = [line for line in lines if re.match(r'^\d+\. ', line)]
    # Unfamiliar output is left intact rather than guessing which facts to cut.
    if len(picks) != len(rows) or any(not isinstance(row.get('price'), (int, float))
                                     or not row.get('name') or row.get('stock', 0) <= 0 for row in rows):
        return compact
    if any(not line.startswith(f"{i}. {row['name']} – {vnd(row['price'])}")
           for i, (line, row) in enumerate(zip(picks, rows), 1)):
        return compact
    extras = [line for line in lines[1:] if line.strip() and line not in picks and line != NOTE]
    finding = re.match(r'^(.*?\bkhông có [^.]*\.)', lines[0]) if lines else None
    if len(rows) == 1:
        description = re.sub(r'^1\. ', '', picks[0])
        over = rows[0]['price'] - budget
        if over > 0 and bound not in ('tren', 'tu', 'hon'):
            answer = (f'Mẫu gần ngân sách nhất là {description}.\n\n'
                      f'Mẫu này còn hàng nhưng vượt ngân sách {vnd(over)}. '
                      f'Bạn có thể tăng thêm {vnd(over)} không?')
        else:
            answer = f'Bạn có thể chọn {description}. Mẫu này còn hàng.'
    else:
        descriptions = []
        for line, row in zip(picks, rows):
            over = row['price'] - budget
            if over > 0 and bound not in ('tren', 'tu', 'hon'):
                line += f' (vượt ngân sách {vnd(over)})'
            descriptions.append(line)
        answer = f'Có {len(rows)} mẫu còn hàng để bạn cân nhắc:\n\n' + '\n'.join(descriptions)
    return '\n\n'.join([*([finding[1]] if finding else []), answer, *extras, 'Bạn kiểm tra lại giá và tồn kho khi đặt mua nhé.'])
