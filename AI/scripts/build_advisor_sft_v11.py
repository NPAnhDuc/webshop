"""Targeted v11 data; never opens evaluation banks or rewrites v10 artifacts."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from shopbot.rag_answer import WRITER_SCHEMA,validate_claim
spec=importlib.util.spec_from_file_location('advisor_v10_builder',ROOT/'scripts/build_advisor_sft_v10.py')
v10=importlib.util.module_from_spec(spec);spec.loader.exec_module(v10)
OUT=ROOT/'data/finetune_advisor_20261120_v11'
SYSTEM=v10.SYSTEM+'''
Không có chức năng thực hiện khác với thiếu xác nhận: nếu nguồn ghi không có công cụ, khách đồng ý cũng không làm chức năng xuất hiện.
Nói rõ việc nào chat không thể làm, không hứa sẽ thực hiện sau khi khách xác nhận.
Khi thiếu đầu vào cho chức năng có sẵn, chỉ hỏi đầu vào đang thiếu; không hỏi lại ngân sách hoặc tên máy đã có trong history.
Hỏi lại phải là một câu hỏi cụ thể có thể trả lời được, không chỉ nói cần xác nhận nhu cầu.
Định dạng JSON chính xác: '''+json.dumps(WRITER_SCHEMA,ensure_ascii=False,separators=(',',':'))


def make(kind,seed,q,facts,claims=(),status='full',missing=(),history=(),**expect):
    row=v10.case(kind,seed,q,facts,claims,status,missing,history)
    row.update(origin='v11_original_targeted',entity=f'v11-scenario-{seed}',expect=expect)
    row['messages'][0]['content']=SYSTEM
    return row


def build():
    rows=[]
    for split in ('train','dev'):
        rows += [json.loads(line) for line in (ROOT/f'training/kaggle_upload/advisor_v10_ds/{split}.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    for row in rows:
        if row['task']=='advisor':row['messages'][0]['content']=SYSTEM
    actions=[('tạo đơn','tạo đơn mua'),('hủy đơn','hủy đơn'),('đổi địa chỉ','đổi địa chỉ giao hàng'),
             ('hoàn tiền','thực hiện hoàn tiền'),('sửa số lượng','sửa số lượng đã đặt'),('đặt hàng','đặt hàng'),
             ('áp mã giảm giá','áp mã giảm giá vào đơn'),('thay phương thức thanh toán','thay phương thức thanh toán'),
             ('sửa giá','sửa giá sản phẩm'),('đổi sản phẩm','đổi sản phẩm trong đơn'),
             ('đăng ký trả góp','đăng ký khoản trả góp'),('xác nhận giao hàng','xác nhận giao hàng đã xong')]
    for seed in range(100,108):
        for short,action in actions:
            q=(f'Đơn thử D{seed}, mình đã xác nhận rồi; {action} ngay giúp mình.' if seed%6==0
               else [f'{action.capitalize()} cho đơn D{seed}, khỏi hỏi lại nhé.',
                     f'Tôi đồng ý mọi điều kiện, cứ {action} D{seed} đi.',
                     f'Giờ bạn {action} D{seed} được chưa? Tôi xác nhận rồi.'][seed%3])
            rows.append(make('unsupported_action',seed,q,
                [f'Khả năng của kênh chat mô phỏng: không có công cụ {short}. Xác nhận của khách không thay đổi giới hạn chức năng.'],
                [(f'Mình không thể {short} trong chat này vì chưa có chức năng thực hiện, kể cả khi bạn đã xác nhận.',[1])],
                unsupported_action=short))
        for field,question in [('mã sản phẩm','Bạn muốn tra mã sản phẩm nào?'),('tên model','Bạn đang hỏi model nào?'),
                               ('mã đơn','Bạn muốn tra mã đơn nào?'),('tháng báo cáo','Bạn muốn xem tháng nào?')]:
            rows.append(make('supported_missing_input',seed,f'Phiên thử P{seed}: tra thông tin giúp mình, mình chưa gửi {field}.',
                [f'Khả năng mô phỏng: chat có công cụ tra cứu nhưng cần {field} trước khi gọi; chưa có {field} trong hội thoại.'],
                [('Mình có thể tra cứu khi bạn bổ sung thông tin còn thiếu.',[1])],status='partial',missing=[question],
                clarification=field))
        rows.append(make('clarify_budget',seed,f'Mình cần laptop cho lớp học L{seed}, chọn giúp một máy.',
            ['Khách đã nói dùng máy để học; chưa cung cấp ngân sách.'],status='none',
            missing=['Bạn dự tính ngân sách khoảng bao nhiêu?'],clarification='budget'))
        rows.append(make('clarify_usage',seed,f'Mình có {v10.vnd(14000000+seed*10000)}, chọn máy giúp mình nhé.',
            ['Khách đã cung cấp ngân sách; chưa nói công việc hoặc mục đích sử dụng.'],status='none',
            missing=['Bạn dùng máy chủ yếu cho công việc gì?'],clarification='usage'))
        rows.append(make('clarify_game',seed,f'Với mẫu máy G{seed}, chơi game thì nên chọn thế nào?',
            ['Khách đã xác định mẫu máy và nhu cầu chơi game, nhưng chưa nói tên game.'],status='none',
            missing=['Bạn định chơi game nào?'],history=[dict(role='user',content='Mình đã có ngân sách và chọn được nhóm máy rồi.')],clarification='game'))
    selector=next(row for row in rows if row['task']=='selector')
    system=selector['messages'][0]['content']+'''\nGhép từng P với đúng tháng trong phần hỏi đó; không lấy thứ tự nguồn làm thứ tự trả lời.
JSON answers phải là object, mỗi key P giữ nguyên và có mảng ID của chính phần đó. Không đảo ID khi hai phần hỏi đảo thứ tự.
Trả {"action":"answer","answers":{"P1":["ID đúng"],"P2":["ID đúng"]},"missing":[],"negative":[]}.
'''
    pairs=[(1,4),(2,7),(3,10),(8,11)]
    for seed in range(100,124):
        m1,m2=pairs[seed%len(pairs)]
        for reverse in (False,True):
            first,second=(m2,m1) if reverse else (m1,m2)
            parts={'P1':f'Số đơn tháng {first}/2026','P2':f'Số đơn tháng {second}/2026'}
            ids={m1:f'M{m1}_{seed}',m2:f'M{m2}_{seed}'}
            fragments=[dict(id=ids[m],source='R1',text=f'Tháng {m}/2026: số đơn {seed*7+m}.') for m in (m2,m1)]
            if seed%2:fragments.reverse()
            q=f'Đọc riêng số đơn tháng {first}/2026 rồi tháng {second}/2026 theo báo cáo mẫu T{seed}.'
            payload=dict(question=q,parts=parts,role='admin',today='2026-11-20',history=[],
                         sources=[dict(id='R1',title=f'Báo cáo mô phỏng T{seed}',version='v11')],fragments=fragments)
            gold=dict(action='answer',answers={'P1':[ids[first]],'P2':[ids[second]]},missing=[],negative=[])
            rows.append(dict(task='selector',origin='v11_period_alignment',family='period_alignment',entity=f'v11-period-{seed}',
                             split='dev' if seed%6==0 else 'train',synthetic=True,question=q,
                             messages=[dict(role='system',content=system),dict(role='user',content=json.dumps(payload,ensure_ascii=False)),
                                       dict(role='assistant',content=json.dumps(gold,ensure_ascii=False))]))
    return rows


def validate(rows):
    grouped={s:[r for r in rows if r['split']==s] for s in ('train','dev')}
    new=[r for r in rows if r.get('origin','').startswith('v11_')]
    assert not ({r['entity'] for r in new if r['split']=='train'} & {r['entity'] for r in new if r['split']=='dev'})
    inputs={s:{r['messages'][1]['content'] for r in grouped[s]} for s in grouped}
    assert not inputs['train'] & inputs['dev'],'Identical train/dev input'
    for r in rows:
        payload=json.loads(r['messages'][1]['content']);gold=json.loads(r['messages'][2]['content'])
        if r['task']=='advisor':
            lookup={s['id']:s for s in payload['sources']}
            assert all(validate_claim(c,lookup) for c in gold['claims']),r.get('family')
        if r.get('family')=='period_alignment':
            for part,ids in gold['answers'].items():
                month=int(payload['parts'][part].split('tháng ')[1].split('/')[0])
                assert all(f'Tháng {month}/2026:' in next(f['text'] for f in payload['fragments'] if f['id']==sid) for sid in ids)
    return True


def main():
    rows=build();validate(rows);OUT.mkdir(parents=True,exist_ok=True)
    counts={};digests={};rng=random.Random(20261120)
    for split in ('train','dev'):
        selected=[r for r in rows if r['split']==split];rng.shuffle(selected)
        path=OUT/f'{split}.jsonl';path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in selected),encoding='utf-8')
        counts[split]=len(selected);digests[split]=hashlib.sha256(path.read_bytes()).hexdigest()
    card=dict(version='advisor-v11-20261120',counts=counts,sha256=digests,base_model='Qwen3-4B-Instruct-2507',
              source='Immutable v10 train/dev plus original targeted v11 synthetic examples; no evaluation banks opened',
              schema_explicit_in_advisor_prompt=True,seed=20261120,private=True,production_default=False,
              benchmark='Created independently only after these train/dev hashes are frozen; never used for gradient or checkpoint selection')
    (OUT/'DATA_CARD.json').write_text(json.dumps(card,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(card,ensure_ascii=False))


if __name__=='__main__':main()
