"""Source-conditioned multi-turn advisor corpus. Explicit input allowlist; no eval reads.

This prepares data only. Repository/demo snapshots are not verified live shop facts.
Whole scenario families AND catalog SKUs are disjoint across train/development.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from shopbot.rag_answer import WRITER,WRITER_SCHEMA,validate_claim

OUT=ROOT/'data/finetune_advisor_multiturn_20261120_v12'
DB=ROOT/'data/business_sql/scenario_v1/shop.sqlite'
DOCS=ROOT/'data/unstructured/managed/e397df083984c120'
POLICIES=('shipping','warranty','returns','installment')
DEV={'battery_limits','exact_price_vs_cap','returns_policy','installment_policy'}
FAMILIES=('price_stock','stock_price','ram_cpu','gpu_ram','light_choice','budget_over',
          'hard_cap','category_switch','ordinal_prices','missing_budget','unknown_budget',
          'benchmark_limit','screen_limit','unsupported_order','shipping_policy','warranty_policy',
          'battery_limits','exact_price_vs_cap','returns_policy','installment_policy')
SYSTEM=WRITER+'''\nHội thoại nhiều lượt: nhớ đối tượng, nhu cầu và ngân sách đã được khách nêu; không coi lời đáp trước là nguồn chứng minh.
Trả lời vừa đủ, không quảng cáo; chỉ hỏi một thông tin cần nhất. Giá đúng nghĩa là bằng giá đó; tối đa nghĩa là không vượt.
Không suy ra giờ pin từ Wh, màu chính xác từ tấm nền, FPS từ tên GPU hay khả năng nâng RAM từ RAM sẵn có.
Nguồn là snapshot repo/demo, không phải dữ liệu thời gian thực hay chính sách đã chủ shop xác nhận. Mọi dữ kiện chỉ có hiệu lực trong nguồn của lượt này.
Khách chọn mẫu không đồng nghĩa chat đã tạo đơn. Không thực hiện hoặc hứa thao tác khi không có công cụ.
'''
SYSTEM+='\nSchema JSON bắt buộc: '+json.dumps(WRITER_SCHEMA,ensure_ascii=False,separators=(',',':'))
LEADS=('Bạn cho mình hỏi: ','Mình muốn biết ','Nói ngắn giúp mình: ','Cho tôi xem ',
       'Tư vấn giúp nhé: ','Mình đang cân nhắc, ','Giải thích giúp mình: ','Bạn kiểm tra nguồn giúp: ',
       'Cho mình xác nhận: ','Mình chưa rõ, ','Hỏi thêm một chút: ','Trả lời thẳng giúp mình: ')


def digest(value):return hashlib.sha256(value).hexdigest()
def vnd(value):return f'{int(value):,}'.replace(',','.')+'đ'
def split_sku(sku):return 'dev' if int(digest(sku.encode())[:8],16)%4==0 else 'train'


def snapshot():
    con=sqlite3.connect(f'file:{DB.as_posix()}?mode=ro',uri=True);con.row_factory=sqlite3.Row
    with con:
        products=[]
        for row in con.execute('SELECT p.*,f.record_json FROM products p LEFT JOIN product_facts f USING(sku) ORDER BY p.sku'):
            p=dict(row);record=json.loads(p.pop('record_json') or '{}')
            p['cpu']=record.get('cpu');p['gpu']=record.get('gpu')
            p['attributes']={k:v for k,v in record.get('attributes',{}).items() if k in ('RAM Type','Display Resolution','Graphics Memory','Graphics Memory Accessibility','Display Type')}
            p['source_status']='repository_demo_snapshot_not_owner_verified'
            products.append(p)
    con.close()
    policies={name:(DOCS/f'policy-{name}-v1.md').read_text(encoding='utf-8') for name in POLICIES}
    provenance={str(DB.relative_to(ROOT)):digest(DB.read_bytes())}
    provenance.update({str((DOCS/f'policy-{name}-v1.md').relative_to(ROOT)):digest((DOCS/f'policy-{name}-v1.md').read_bytes()) for name in POLICIES})
    return dict(products=products,policies=policies,provenance=provenance,status='repository_demo_not_live_shop',snapshot_date='2026-11-20')


def build(snap,variants=None):
    registry={};conversations=[];rows=[]
    def source(id,text,path,kind):
        entry=dict(id=id,text=text,origin=path,kind=kind,sha256=digest(text.encode()),snapshot_date=snap['snapshot_date'])
        if id in registry:assert registry[id]==entry
        registry[id]=entry
        return id
    def catalog(p):
        sku=p['sku'];name=p['name'];ids={}
        values={'price':f"{name}: giá {vnd(p['price'])} trong snapshot danh mục.",
                'stock':f"{name}: {'còn hàng' if p['stock']>0 else 'hết hàng'} trong snapshot; chưa xác nhận tồn kho thời gian thực."}
        for key,label in [('ram','RAM sẵn có'),('weight','khối lượng'),('cpu','CPU'),('gpu','GPU')]:
            if p.get(key):
                unit={'ram':' GB','weight':' kg'}.get(key,'')
                values[key]=f'{name}: {label} {p[key]}{unit}.'
        for key,label in [('RAM Type','loại RAM'),('Display Resolution','độ phân giải màn hình')]:
            if p['attributes'].get(key):values[key]=f"{name}: {label} {p['attributes'][key]}."
        values['limits']=f'Phạm vi hồ sơ {name} trong snapshot này không chứa kết quả benchmark FPS, phép đo giờ sử dụng pin thực tế, sức khỏe pin từng chiếc, số đo màu hay xác nhận nâng cấp RAM.'
        for key,text in values.items():ids[key]=source(f'catalog:{sku}:{key}',text,'data/business_sql/scenario_v1/shop.sqlite#products/'+sku,'repo_snapshot_scope' if key=='limits' else 'repo_catalog')
        return ids
    def wording(kind,j,name,budget=None):
        choices=(variants or {}).get(kind,[])
        if choices:
            return choices[j%len(choices)].replace('{name}',name).replace('{budget}',vnd(budget or 0))
        forms={'price':f'{name} giá bao nhiêu?','stock':f'{name} còn hàng không?','ram':f'{name} có bao nhiêu RAM sẵn có?',
               'budget':f'Tối đa {vnd(budget or 0)} thì {name} có vừa ngân sách không?'}
        return LEADS[j]+forms[kind]
    for family in FAMILIES:
        split='dev' if family in DEV else 'train'
        pool=[p for p in snap['products'] if split_sku(p['sku'])==split and p['category']=='laptop' and p.get('ram') and p.get('cpu') and p.get('weight')]
        other=[p for p in snap['products'] if split_sku(p['sku'])==split and p['category']!='laptop']
        assert len(pool)>=2 and other
        for j in range(12):
            a=pool[j%len(pool)];b=pool[(j+1)%len(pool)];ai=catalog(a);bi=catalog(b)
            name=a['name'];turns=[];entities=set()
            def add(q,text='',ids=(),missing=None,status='full'):
                turns.append(dict(user=q,answerability=status,claims=[dict(text=text,evidence=[dict(id=i,quote=registry[i]['text']) for i in ids])] if text else [],missing=[missing] if missing else []))
                for id in ids:
                    if id.startswith('catalog:'):entities.add(id.split(':')[1])
            price=f"{name} có giá {vnd(a['price'])} theo snapshot."
            stock=f"{name} {'còn hàng' if a['stock']>0 else 'hết hàng'} theo snapshot; cần kiểm tra lại tồn kho khi mua."
            if family in ('price_stock','stock_price'):
                first='price' if family=='price_stock' else 'stock';second='stock' if first=='price' else 'price'
                add(wording(first,j,name),price if first=='price' else stock,[ai[first]])
                add('Còn hàng không?' if second=='stock' else 'Giá của con đó thì sao?',stock if second=='stock' else price,[ai[second]])
                add('Thông tin này có phải cập nhật trực tiếp không?', 'Đây là snapshot danh mục, chưa phải xác nhận giá và tồn kho thời gian thực.',[ai['price'],ai['stock']])
            elif family in ('ram_cpu','gpu_ram'):
                key='ram' if family=='ram_cpu' else 'gpu'
                if key not in ai:key='cpu'
                add(wording('ram',j,name) if key=='ram' else LEADS[j]+f'{name} dùng {key.upper()} gì?',registry[ai[key]]['text'],[ai[key]])
                key2='cpu' if family=='ram_cpu' else 'ram'
                add('CPU của máy đó thì sao?' if key2=='cpu' else 'RAM máy đó có bao nhiêu?',registry[ai[key2]]['text'],[ai[key2]])
                add('Vậy nâng RAM được đúng không?', 'Hồ sơ hiện có chưa xác nhận khả năng nâng cấp RAM của mẫu này.',[ai['limits']],status='partial',missing='Bạn có mã cấu hình hoặc tài liệu nâng cấp của máy không?')
            elif family=='light_choice':
                light=min((a,b),key=lambda p:p['weight']);li=ai if light is a else bi
                add(LEADS[j]+f'Giữa {name} và {b["name"]}, mẫu nào nhẹ hơn?',f"{light['name']} nhẹ hơn hoặc bằng mẫu còn lại: {light['weight']} kg.",[ai['weight'],bi['weight']])
                add('Giá mẫu nhẹ hơn là bao nhiêu?',registry[li['price']]['text'],[li['price']])
                add('Nhẹ hơn có nghĩa là chạy nhanh hơn không?','Khối lượng chưa đủ để kết luận hiệu năng; hồ sơ này chưa có benchmark so sánh.',[ai['weight'],bi['weight'],li['limits']])
            elif family=='exact_price_vs_cap':
                comparison=source(f'derived:exact:{a["sku"]}:{b["sku"]}',f"Đối chiếu bằng code: {name} giá {vnd(a['price'])}; {b['name']} giá {vnd(b['price'])}. Giá đúng {vnd(a['price'])} yêu cầu bằng mức đó; giá tối đa cho phép thấp hơn hoặc bằng mức đó. {b['name']} {'bằng' if b['price']==a['price'] else 'không bằng'} giá {vnd(a['price'])}.",'deterministic:exact_price_comparison','derived_not_shop_fact')
                add(LEADS[j]+f'{name} có giá đúng {vnd(a["price"])} không?',price,[ai['price'],comparison])
                add(f'{b["name"]} có giá đúng mức đó không?',f"{b['name']} giá {vnd(b['price'])}, "+('bằng mức đã nêu.' if b['price']==a['price'] else 'không bằng mức đã nêu.'),[bi['price'],comparison])
                add('Mình nói giá đúng, không phải giá tối đa nhé.','Giá đúng yêu cầu bằng mức đã nêu; tối đa cho phép bằng hoặc thấp hơn mức đó.',[comparison])
            elif family in ('budget_over','hard_cap'):
                budget=a['price']-100000 if family=='budget_over' else a['price']
                calc=source(f'derived:{family}:{a["sku"]}',f"Đối chiếu bằng code: giá {vnd(a['price'])}; ngân sách {vnd(budget)}; {'vượt '+vnd(a['price']-budget) if a['price']>budget else 'không vượt ngân sách'}. Giá đúng là bằng; tối đa là không lớn hơn.",'deterministic:integer_comparison','derived_not_shop_fact')
                add(wording('budget',j,name,budget),f"{name} giá {vnd(a['price'])}, "+(f"vượt mức của bạn {vnd(a['price']-budget)}." if a['price']>budget else 'không vượt mức của bạn.'),[ai['price'],calc])
                add('Không cố thêm được đâu, vậy có khớp không?', 'Mẫu này không đáp ứng trần ngân sách bạn nêu.' if a['price']>budget else 'Mẫu này đáp ứng trần ngân sách đã nêu về mặt giá; tồn kho vẫn cần kiểm tra riêng.',[calc])
                add('Giá đúng và tối đa có khác nhau không?','Giá đúng yêu cầu bằng mức đã nêu; tối đa cho phép bằng hoặc thấp hơn mức đó.',[calc])
            elif family=='category_switch':
                c=other[j%len(other)];ci=catalog(c)
                add('Mình đang cân nhắc laptop trước, '+wording('price',j,name),price,[ai['price']])
                add(f'Thôi đổi sang {c["name"]}, giá bao nhiêu?',registry[ci['price']]['text'],[ci['price']])
                add('Con vừa đổi sang còn hàng không?',registry[ci['stock']]['text'],[ci['stock']])
            elif family=='ordinal_prices':
                order=source(f'order:{family}:{split}:{j}',f'Danh sách được khách tham chiếu: mẫu đầu là {name}; mẫu thứ hai là {b["name"]}.','synthetic:dialogue_order','synthetic_user_context')
                add(LEADS[j]+f'Cho mình biết giá hai mẫu {name} rồi {b["name"]}.',f"{name} giá {vnd(a['price'])}; {b['name']} giá {vnd(b['price'])} theo snapshot.",[ai['price'],bi['price'],order])
                add('Con thứ hai giá bao nhiêu?',registry[bi['price']]['text'],[bi['price'],order])
                add('Còn con đầu còn hàng không?',registry[ai['stock']]['text'],[ai['stock'],order])
            elif family in ('missing_budget','unknown_budget'):
                first='Mình cần laptop cho việc học, chọn giúp mình.' if family=='missing_budget' else 'Mình cần máy để học và làm bảng tính, chưa chọn được mẫu.'
                add(LEADS[j]+first,missing='Bạn dự tính ngân sách khoảng bao nhiêu?',status='none')
                if family=='missing_budget':
                    user=f'Mình có {vnd(a["price"])}; đang xem {name}.'
                    add(user,price,[ai['price']])
                    add('Mẫu đó dùng CPU gì?',registry[ai['cpu']]['text'],[ai['cpu']])
                else:
                    add('Ngân sách mình chưa biết, tư vấn nhu cầu trước đi.',missing='Bạn thường dùng phần mềm nào?',status='none')
                    add(f'Mình dùng bảng tính; đang xem {name}, RAM có bao nhiêu?',registry[ai['ram']]['text'],[ai['ram']])
            elif family in ('benchmark_limit','battery_limits','screen_limit'):
                topic={'benchmark_limit':'chơi game','battery_limits':'pin','screen_limit':'màn hình'}[family]
                add(f'Mình quan tâm {topic}. '+wording('price',j,name),price,[ai['price']])
                q={'benchmark_limit':'Con này chắc chắn đạt mức FPS cao trong mọi game không?', 'battery_limits':'Con đó dùng văn phòng chắc được cả ngày không?', 'screen_limit':'Màn này có chắc màu chuẩn để làm ảnh không?'}[family]
                text={'benchmark_limit':'Hồ sơ chưa có benchmark, nên mình không thể cam kết FPS.', 'battery_limits':'Hồ sơ chưa có phép đo pin thực tế cho máy và tác vụ này, nên mình chưa thể cam kết thời lượng.', 'screen_limit':'Hồ sơ chưa có số đo màu; chỉ loại tấm nền hoặc độ phân giải chưa đủ xác nhận màu chính xác.'}[family]
                add(q,text,[ai['limits']])
                add('Vậy cho mình biết RAM sẵn có trước.',registry[ai['ram']]['text'],[ai['ram']])
            elif family=='unsupported_order':
                cap=source('capability:customer:no_write','Kênh chat tư vấn không có công cụ tạo đơn hoặc thực hiện giao dịch. Khách đồng ý không làm xuất hiện công cụ; hỏi giá vẫn được.','synthetic:explicit_customer_capability','capability_fixture')
                add(LEADS[j]+f'Đặt mua {name} giúp mình.','Mình chưa có công cụ tạo đơn trong chat nên chưa đặt hàng cho bạn.',[cap])
                add('Tôi đồng ý, làm luôn đi.','Dù bạn xác nhận, chat vẫn chưa có công cụ tạo đơn và chưa thực hiện giao dịch.',[cap])
                add('Thế chỉ cho mình giá mẫu đó thôi.',price,[ai['price']])
            else:
                kind=family.removesuffix('_policy');policy=snap['policies'][kind]
                paragraphs=[p.strip() for p in policy.split('\n\n') if p.strip() and not p.startswith('#')]
                ids=[source(f'policy:{kind}:{n}',text,f'data/unstructured/managed/e397df083984c120/policy-{kind}-v1.md#paragraph{n}','repo_policy_not_owner_verified') for n,text in enumerate(paragraphs)]
                options={
                    'shipping': [('Giao hàng về tỉnh mất bao lâu?',3),('Được kiểm tra hàng trước khi nhận không?',4),('Miễn phí giao hàng từ mức nào?',0)],
                    'warranty': [('Laptop bảo hành bao lâu?',0),('Chuột thì sao?',2),('Rơi vỡ có được bảo hành không?',5)],
                    'returns': [('Đổi sản phẩm lỗi có điều kiện gì?',0),('Hết hàng cùng mẫu thì sao?',1),('Trả hàng trong thời hạn quy định được hoàn bao nhiêu?',3)],
                    'installment': [('Trả góp qua thẻ có kỳ hạn nào?',0),('Sản phẩm nào được áp dụng?',1),('CCCD cũng miễn lãi đúng không?',3)]}[kind]
                for n,(q,index) in enumerate(options):
                    selected=[2,3] if kind=='returns' and n==2 else [0,1] if kind=='installment' and n==0 else [index]
                    add((LEADS[j] if n==0 else '')+q,' '.join(paragraphs[i] for i in selected),[ids[i] for i in selected])
            cid=f'v12-{family}-{j:02}'
            conv=dict(id=cid,family=family,split=split,synthetic_dialogue=True,source_status=snap['status'],entity_ids=sorted(entities),turns=turns)
            history=[]
            for n,t in enumerate(turns):
                gold={k:t[k] for k in ('answerability','claims','missing')}
                used={e['id'] for c in t['claims'] for e in c['evidence']}
                # Include real distractors; prior text is context, not evidence.
                if used and entities:used.update((ai['price'],ai['limits']))
                payload=dict(question=t['user'],history=list(history),sources=[registry[id] for id in sorted(used)])
                row=dict(id=f'{cid}:turn{n+1}',conversation_id=cid,task='advisor',family=family,split=split,entity_ids=sorted(entities),synthetic=True,
                         source_status=snap['status'],messages=[dict(role='system',content=SYSTEM),dict(role='user',content=json.dumps(payload,ensure_ascii=False)),dict(role='assistant',content=json.dumps(gold,ensure_ascii=False))])
                rows.append(row)
                rendered=' '.join([c['text'] for c in t['claims']]+t['missing'])
                history.extend([dict(role='user',content=t['user']),dict(role='assistant',content=rendered)])
            conversations.append(conv)
    return conversations,rows,registry


def validate(conversations,rows,registry):
    assert len(conversations)==240 and len(rows)==720
    assert all(digest(s['text'].encode())==s['sha256'] for s in registry.values())
    families={s:{r['family'] for r in rows if r['split']==s} for s in ('train','dev')}
    entities={s:{id for r in rows if r['split']==s for id in r['entity_ids']} for s in ('train','dev')}
    assert not families['train']&families['dev'],'Family leakage'
    assert not entities['train']&entities['dev'],'SKU leakage'
    inputs={s:{r['messages'][1]['content'] for r in rows if r['split']==s} for s in ('train','dev')}
    assert not inputs['train']&inputs['dev'],'Identical inputs across split'
    assert sum(len(v) for v in inputs.values())==len(rows),'Duplicate complete input'
    assert len({r['id'] for r in rows})==len(rows)
    for conv in conversations:
        assert len(conv['turns'])==3
        history=[]
        matching=[r for r in rows if r['conversation_id']==conv['id']]
        for t,row in zip(conv['turns'],matching):
            assert row['split']==conv['split'] and row['family']==conv['family']
            assert row['entity_ids']==conv['entity_ids']
            payload=json.loads(row['messages'][1]['content']);gold=json.loads(row['messages'][2]['content'])
            assert set(gold)=={'answerability','claims','missing'}
            assert gold['answerability'] in ('full','partial','none','conflict')
            assert payload['question']==t['user']
            assert payload['history']==history
            assert len(gold['missing'])<=1 and len(gold['claims'])<=1
            lookup={s['id']:s for s in payload['sources']}
            assert all(split_sku(s['id'].split(':')[1])==row['split'] for s in payload['sources'] if s['id'].startswith('catalog:'))
            for c in gold['claims']:
                assert validate_claim(c,lookup) is not None, row['id']
                for e in c['evidence']:assert registry[e['id']]['text']==e['quote']
            assert gold['claims'] or gold['missing']
            assert sum(c['text'].count('?') for c in gold['claims'])+sum(q.count('?') for q in gold['missing'])<=1
            history.extend([dict(role='user',content=t['user']),dict(role='assistant',content=' '.join([c['text'] for c in t['claims']]+t['missing']))])
    return dict(conversations=len(conversations),turns=len(rows),split_conversations={s:sum(c['split']==s for c in conversations) for s in ('train','dev')},split_turns={s:sum(r['split']==s for r in rows) for s in ('train','dev')},family_disjoint=True,sku_disjoint=True,input_disjoint=True,claims_exact_quote_and_numeric_checked=True,history_checked=True)


def write(snap,conversations,rows,registry):
    report=validate(conversations,rows,registry)
    OUT.mkdir(parents=True,exist_ok=True)
    def dump(name,value):
        (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    dump('source_snapshot.json',snap);dump('source_registry.json',registry)
    for split in ('train','dev'):
        for name,items in [(f'{split}.jsonl',[r for r in rows if r['split']==split]),(f'{split}_conversations.jsonl',[r for r in conversations if r['split']==split])]:
            (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items),encoding='utf-8')
    dump('validation.json',report)
    dump('manifest.json',dict(status='DATA_PREPARED_NOT_TRAINED',version='advisor_multiturn_v12',training_target='source-conditioned JSON advisor writer; not a router/selector or live deployed model',validation=report,source_provenance=snap['provenance'],system_sha256=digest(SYSTEM.encode()),file_sha256={p.name:digest(p.read_bytes()) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'},limitations=['Repository/demo prices and inventory are snapshots, not live shop facts; policies need owner verification before business use','Synthetic dialogues from20template families, not240 independent customer cases; repeated wording is possible within split','Dev families and SKUs disjoint but not a blind independent evaluation; source facts are supplied at inference','Previous12-conversation36-turn regression draft is excluded; no evaluation bank, customer logs, secret or previous SFT imported','No training, upload, model evaluation, deployment or promotion performed']))
    return report


if __name__=='__main__':
    snap=snapshot()
    variants_path=ROOT.parent/'outputs/ai-data-v12-20261120/gemini/reviewed-questions.json'
    variants=json.loads(variants_path.read_text(encoding='utf-8')) if variants_path.exists() else None
    snap['reviewed_question_variants']=variants
    conv,rows,registry=build(snap,variants)
    print(json.dumps(write(snap,conv,rows,registry),ensure_ascii=False))
