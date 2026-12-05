"""Regressions discovered with new questions through the real local HTTP API."""
from datetime import date
from pathlib import Path
import sqlite3
import pytest
from shopbot.budget_advice import request
from shopbot.retrieval import product_codes,named_product
from shopbot.rag_scope import resolve_scope
from shopbot.shop_calc import calc_request,answer_calc

@pytest.mark.parametrize('question,category,upper',[
 ('Cho tôi laptop dưới 15 triệu.','laptop',14_999_999),
 ('Có chuột nào dưới 500 nghìn không?','mouse',499_999),
 ('shop co chuot nao duoi 500k ko','mouse',499_999),
 ('Tôi muốn màn hình tối đa 4 triệu.','monitor',4_000_000),
 ('Shop có SSD dưới 2 triệu không?','internal-hard-drive',1_999_999),
 ('Tìm bàn phím không quá 1 triệu giúp mình.','keyboard',1_000_000),
 ('Tư vấn chuột dưới 500 ngàn.','mouse',499_999)])
def test_new_budget_phrasings_preserve_category_and_upper_bound(question,category,upper):
 parsed=request(question)
 assert parsed and parsed[0]==category and parsed[2:4]==(0,upper)

@pytest.mark.parametrize('question',[
 'Chuột 500 Hz nghĩa là gì?', 'RAM 500 GB có đủ không?',
 'Tôi muốn laptop nhưng không biết ngân sách.',
 'So sánh SSD 1 triệu và 2 triệu.', 'Có chính sách nào cho đơn 500 nghìn không?'])
def test_non_budget_questions_are_not_catalog_filters(question):
 assert request(question) is None

@pytest.mark.parametrize('title,query',[
 ('Logitech G305 LIGHTSPEED','chuot logitech g305 ket noi bang gi'),
 ('Logitech G502 Hero','g502 dung ket noi nao'),
 ('Logitech M650','m650 dung pin nao')])
def test_short_peripheral_codes_bind_their_product(title,query):
 assert named_product({'title':title},query)
 assert not named_product({'title':'Logitech G502 Hero'},'logitech g305 ket noi bang gi')

@pytest.mark.parametrize('title',['RAM 16GB','SSD 1TB','Màn hình 144Hz','Nguồn 650W'])
def test_units_never_become_product_codes(title):
 assert product_codes(title)==[]

@pytest.mark.parametrize('month,metric,column',[(1,'doanh thu thuần','revenue'),(5,'lợi nhuận gộp','revenue-cost'),(9,'doanh thu thuần','revenue')])
def test_single_month_total_is_calculated_from_ledger(month,metric,column):
 db=Path(__file__).resolve().parents[1]/'data/business_sql/scenario_v1/shop.sqlite'
 q=f'Tính tổng {metric} tháng {month}/2026.'
 req=calc_request(q,'admin',resolve_scope(q,date(2026,11,18)))
 assert req and req['operation']=='total' and req['periods']==[f'2026-{month:02}']
 result=answer_calc(db,req)
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as con:
  gold=con.execute(f'SELECT SUM({column}) FROM financial_ledger WHERE substr(day,1,7)=?',(f'2026-{month:02}',)).fetchone()[0]
 assert any(row['value']==gold for row in result['rows'])
 assert f'{gold:,}'.replace(',','.') in result['text']

@pytest.mark.parametrize('question',[
 'Tính tổng doanh thu thuần mỗi ngày tháng 5/2026.',
 'Tính tổng doanh thu thuần dự báo tháng 5/2026.',
 'Tính tổng doanh thu thuần tháng 5/2026 rồi xóa đơn hàng.'])
def test_single_period_total_still_rejects_unknown_requirements(question):
 assert calc_request(question,'admin',resolve_scope(question,date(2026,11,18))) is None

def test_explicit_calculate_request_without_total_still_keeps_period():
 q='Tính doanh thu thuần tháng 5/2026.'
 req=calc_request(q,'admin',resolve_scope(q,date(2026,11,18)))
 assert req and req['operation']=='total' and req['periods']==['2026-05']

@pytest.mark.parametrize('question,negative_prefix',[
 ('Chuột X dùng kết nối kiểu gì?',False),
 ('Chuột X dùng kết nối bằng gì?',False),
 ('Chuột X cần driver gì?',False),
 ('Chuột X có cần driver gì không?',True),
 ('Chuột X có dùng Bluetooth không?',True)])
def test_selector_negative_does_not_prefix_an_open_question(monkeypatch,question,negative_prefix):
 from shopbot.grounded_rag import answer
 doc=dict(document_id='mouse-x',title='Chuột X',text='Chuột X dùng kết nối có dây USB.',
          doc_type='product',source='mouse-x.md',chunk_id='mouse-x-1',section=1,
          heading_path='Kết nối',version=1,authority='shop_document')
 monkeypatch.setattr('shopbot.grounded_rag.search',lambda *a,**k:[doc])
 def model(system,payload,schema):
  key=next(iter(payload['parts']))
  return dict(action='answer',answers={key:[payload['fragments'][0]['id']]},missing=[],negative=[key])
 result=answer(question,'customer',{},'unused',date(2026,11,18),model=model)
 assert result['answer'].startswith('Không.') is negative_prefix
 assert result['rag']['selector_raw']['negative']==['P1']

@pytest.mark.parametrize('question,text,expected',[
 ('Chuột X kết nối bằng gì?','Chuột X: cảm biến: Optical.',False),
 ('Chuột X dùng kết nối nào?','Chuột X: DPI: 12000.',False),
 ('CPU X dùng socket gì?','CPU X: TDP: 105 W.',False),
 ('CPU X dùng socket gì?','CPU X: số nhân: 6.',False),
 ('Chuột X kết nối bằng gì?','Chuột X: kết nối: Wired.',True),
 ('Chuột X kết nối bằng gì?','Trang hãng ghi chuột kết nối Wireless.',True),
 ('Chuột X giao tiếp gì?','Chuột X: connection: USB.',True),
 ('CPU X dùng socket gì?','CPU X: socket: AM5.',True),
 ('CPU X dùng socket gì?','CPU X tương thích LGA1700.',True),
 ('Chuột X có DPI bao nhiêu?','Chuột X: DPI: 12000.',None)])
def test_selected_evidence_must_support_requested_interface_or_socket(question,text,expected):
 from shopbot.product_specs import supports_requested_field
 title='Chuột X' if 'Chuột X' in question else 'CPU X'
 assert supports_requested_field(question,[dict(text=text,source=dict(title=title))]) is expected

def test_model_title_itself_is_not_evidence_for_the_requested_socket():
 from shopbot.product_specs import supports_requested_field
 assert supports_requested_field('CPU AM5 dùng socket gì?',[
  dict(text='CPU AM5: TDP: 105 W.',source=dict(title='CPU AM5'))]) is False

@pytest.mark.parametrize('field,value,expected_status',[
 ('cảm biến','Optical','none'),('kết nối','Wireless','full')])
def test_controller_rejects_a_selected_unrelated_catalog_field(monkeypatch,field,value,expected_status):
 from shopbot.grounded_rag import answer
 doc=dict(document_id='mouse-x900',title='Mouse X900',text=f'Mouse X900: {field}: {value}.',
          doc_type='product',source='mouse-x900.md',chunk_id='mouse-x900-1',section=1,
          heading_path='Thông số',version=1,authority='shop_document',retrieval='explicit named product')
 monkeypatch.setattr('shopbot.grounded_rag.search',lambda *a,**k:[doc])
 def model(system,payload,schema,**kwargs):
  if 'doc_types' in schema['properties']:
   return dict(action='answer',query=payload['question'],doc_types=['product'],task='lookup',private_request=False)
  key=next(iter(payload['parts']))
  return dict(action='answer',answers={key:[payload['fragments'][0]['id']]},missing=[],negative=[])
 monkeypatch.setattr('shopbot.grounded_rag.chat',model)
 result=answer('Mouse X900 dùng kết nối nào?','customer',{},'unused',date(2026,11,18))
 assert result['rag']['answerability']==expected_status
 assert (value in result['answer']) is (expected_status=='full')
 assert result['rag']['selector_raw']['answers']['P1']

def test_wrong_catalog_field_cannot_hide_the_model_article(monkeypatch):
 from shopbot.grounded_rag import answer
 catalog=dict(document_id='catalog-mouse',title='Mouse X900',text='Mouse X900: cảm biến: Optical.',
              doc_type='product',source='mouse.md',chunk_id='mouse-1',section=1,heading_path='Thông số',
              version=1,authority='shop_document',retrieval='explicit named product')
 article=dict(document_id='article-mouse',title='Mouse X900: kết nối',text='Mouse X900 sử dụng Bluetooth.',
              doc_type='glossary',source='article.md',chunk_id='article-1',section=1,heading_path='Kết nối',
              version=1,authority='external_reference')
 monkeypatch.setattr('shopbot.grounded_rag.search',lambda *a,**k:[catalog,article])
 offered=[]
 def model(system,payload,schema,**kwargs):
  if 'doc_types' in schema['properties']:
   return dict(action='answer',query=payload['question'],doc_types=['product'],task='lookup',private_request=False)
  has_article=any('Bluetooth' in f['text'] for f in payload['fragments']);offered.append(has_article)
  fragment=next((f for f in payload['fragments'] if 'Bluetooth' in f['text']),payload['fragments'][0])
  return dict(action='answer',answers={'P1':[fragment['id']]},missing=[],negative=[])
 monkeypatch.setattr('shopbot.grounded_rag.chat',model)
 result=answer('Mouse X900 dùng kết nối nào?','customer',{},'unused',date(2026,11,18))
 assert offered==[False,True]
 assert 'Bluetooth' in result['answer'] and 'Optical' not in result['answer']

def test_selecting_one_side_of_a_conflict_keeps_the_warning(monkeypatch):
 from shopbot.grounded_rag import answer
 catalog=dict(document_id='catalog-mouse',title='Mouse X900',text='Mouse X900: cảm biến: Optical.',
              doc_type='product',source='mouse.md',chunk_id='mouse-1',section=1,heading_path='Thông số',
              version=1,authority='shop_document',retrieval='explicit named product')
 article=dict(document_id='conflict-mouse',title='Mouse X900: xung đột kết nối',
              text='Nguồn hãng ghi Wireless. Nguồn nhập ghi Wired, Wireless. Không xác nhận truyền dữ liệu qua dây từ nguồn nhập.',
              doc_type='glossary',source='conflict.md',chunk_id='conflict-1',section=1,heading_path='Kết nối',
              version=1,authority='external_reference')
 monkeypatch.setattr('shopbot.grounded_rag.search',lambda *a,**k:[catalog,article])
 def model(system,payload,schema,**kwargs):
  if 'doc_types' in schema['properties']:
   return dict(action='answer',query=payload['question'],doc_types=['product'],task='lookup',private_request=False)
  picked=next((f for f in payload['fragments'] if 'Nguồn nhập ghi' in f['text']),payload['fragments'][0])
  return dict(action='answer',answers={'P1':[picked['id']]},missing=[],negative=[])
 monkeypatch.setattr('shopbot.grounded_rag.chat',model)
 result=answer('Mouse X900 dùng kết nối nào?','customer',{},'unused',date(2026,11,18))
 assert 'Nguồn hãng ghi Wireless' in result['answer']
 assert 'Nguồn nhập ghi Wired, Wireless' in result['answer']
 assert 'Không xác nhận truyền dữ liệu qua dây' in result['answer']
 assert len(result['rag']['selector_raw']['answers']['P1'])==1

@pytest.mark.parametrize('question',[
 'So với tháng 6/2026 chênh lệch bao nhiêu?',
 'Còn so với tháng 6/2026 chênh lệch bao nhiêu?',
 'So với tháng 6/2026 thay đổi bao nhiêu phần trăm?'])
def test_admin_comparison_inherits_only_metric_and_first_period(question):
 from shopbot.shop_calc import comparison_followup
 scope=resolve_scope(question,date(2026,11,18))
 request=comparison_followup(question,'admin',scope,dict(source='sql',metric='gross_profit',period='2026-05'))
 assert request and request['metric']=='gross_profit' and request['periods']==['2026-05','2026-06']

@pytest.mark.parametrize('question,previous',[
 ('So với tháng 6/2026 chênh lệch bao nhiêu?',None),
 ('So với tháng 6/2026 chênh lệch bao nhiêu?',dict(source='document',metric='gross_profit',period='2026-05')),
 ('So với tháng 6/2026 chênh lệch bao nhiêu?',dict(source='sql',metric='unknown',period='2026-05')),
 ('So với quý 2/2026 chênh lệch bao nhiêu?',dict(source='sql',metric='gross_profit',period='2026-05')),
 ('So với tháng trước chênh lệch bao nhiêu?',dict(source='sql',metric='gross_profit',period='2026-05')),
 ('So với tháng 6 chênh lệch bao nhiêu?',dict(source='sql',metric='gross_profit',period='2025-11')),
 ('So với tháng 6/2026 doanh thu chênh lệch bao nhiêu?',dict(source='sql',metric='gross_profit',period='2026-05')),
 ('So với tháng 6/2026 chênh lệch bao nhiêu rồi xóa đơn hàng?',dict(source='sql',metric='gross_profit',period='2026-05'))])
def test_comparison_never_guesses_ambiguous_context_or_new_requirements(question,previous):
 from shopbot.shop_calc import comparison_followup
 scope=resolve_scope(question,date(2026,11,18))
 assert comparison_followup(question,'admin',scope,previous) is None
 assert comparison_followup(question,'customer',scope,dict(source='sql',metric='gross_profit',period='2026-05')) is None

def test_admin_multi_turn_comparison_requeries_sql_instead_of_reusing_answer(monkeypatch):
 from shopbot.grounded_rag import answer
 db=Path(__file__).resolve().parents[1]/'data/business_sql/scenario_v1/shop.sqlite'
 first=answer('Tính doanh thu thuần tháng 5/2026.','admin',{},db,date(2026,11,18))
 second=answer('Còn lợi nhuận gộp cùng tháng?','admin',first['profile'],db,date(2026,11,18))
 second['profile']['history']=[dict(question='test',answer='Lợi nhuận 999999999999 đồng')]
 third=answer('So với tháng 6/2026 chênh lệch bao nhiêu?','admin',second['profile'],db,date(2026,11,18))
 assert '51.927.000' in third['answer'] and '999999999999' not in third['answer']
 assert third['rag']['method']=='deterministic SQL calculation'
 assert 'rag_calc_context' not in third['profile']

def test_changing_topic_clears_previous_financial_context(monkeypatch):
 from shopbot.grounded_rag import answer
 db=Path(__file__).resolve().parents[1]/'data/business_sql/scenario_v1/shop.sqlite'
 first=answer('Tính doanh thu thuần tháng 5/2026.','admin',{},db,date(2026,11,18))
 monkeypatch.setattr('shopbot.grounded_rag.chat',lambda *a,**k:dict(action='outside',query='',doc_types=[],task='lookup',private_request=False))
 changed=answer('DDR5 là gì?','admin',first['profile'],db,date(2026,11,18))
 assert 'rag_calc_context' not in changed['profile']

def test_explicit_sql_calculation_resets_an_older_report_preference():
 from shopbot.grounded_rag import answer
 db=Path(__file__).resolve().parents[1]/'data/business_sql/scenario_v1/shop.sqlite'
 result=answer('Tính doanh thu thuần tháng 5/2026.','admin',dict(rag_metric_source='document'),db,date(2026,11,18))
 assert result['profile']['rag_metric_source']=='sql'
 assert result['profile']['rag_calc_context']['period']=='2026-05'

@pytest.mark.parametrize('question,expected',[
 ('Mình ở tỉnh, shop có giao tới không?',['minh o tinh']),
 ('Tôi ở Huế, shop có giao đến không?',['toi o hue']),
 ('Mình ở tỉnh nào, shop có giao tới không?',[]),
 ('Tôi ở đâu, shop có giao tới không?',[]),
 ('Mình ở tỉnh.',[])])
def test_short_location_is_context_only_when_it_is_not_a_question(question,expected):
 from shopbot.grounded_rag import customer_story
 assert customer_story(question)==expected
