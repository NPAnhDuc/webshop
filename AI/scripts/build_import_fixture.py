"""Create the documented synthetic POS CSV fixture from scenario_v1 September rows."""
from __future__ import annotations
import csv, json, sqlite3
from datetime import date, datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/'AI/data/business_sql/scenario_v1/shop.sqlite'
OUT=ROOT/'AI/data/import_fixtures'
CSV_PATH=OUT/'pos_demo_v1.csv'
META_PATH=OUT/'pos_demo_v1.json'
HEADERS=['order_no','order_date','sales_channel','customer_code','product_code','qty','unit_price','discount','return_flag']

def fmt_money(value,index=0):
    if index%4==0:return f'{value:,} VND'
    if index%4==1:return f'{value:,}'.replace(',','.')+'đ'
    if index%4==2 and value%10_000==0:return f'{value/1_000_000:.2f}tr'
    return str(value)

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True)
    con.execute('PRAGMA query_only=ON')
    source=con.execute('''SELECT o.id,o.day,o.channel,o.customer_id,oi.sku,oi.quantity,oi.list_price,oi.discount
       FROM orders o JOIN order_items oi ON oi.order_id=o.id
       WHERE o.day>='2026-09-01' AND o.day<'2026-10-01' ORDER BY o.day,o.id,oi.id LIMIT 20''').fetchall()
    products={r[0]:r[1] for r in con.execute('SELECT sku,price FROM products')}
    con.close()
    if len(source)<10:raise RuntimeError('Scenario fixture needs at least 10 September sale rows')
    rows=[]
    for i,(order_id,day,channel,customer,sku,qty,price,discount) in enumerate(source):
        d=date.fromisoformat(day)
        formatted=(d.strftime('%d/%m/%Y'),d.isoformat(),d.strftime('%d-%m-%y'))[i%3]
        alias={'store':'retail','website':'online','social':'facebook'}.get(channel,channel)
        rows.append({'order_no':f'POS26-{order_id}','order_date':formatted,'sales_channel':alias,
          'customer_code':customer,'product_code':f' {sku.upper()} ','qty':str(qty),
          'unit_price':fmt_money(int(price),i),'discount':fmt_money(int(discount),i),'return_flag':'false'})
    expected={}
    # Each injected record isolates one validator reason.
    bad=dict(rows[0]);bad.update(order_no='POS26-ERR-SKU',product_code='SKU-NOT-IN-CATALOG');rows.append(bad);expected['unknown_sku']=1
    bad=dict(rows[1]);bad.update(order_no='POS26-ERR-DATE',order_date='32/13/2026');rows.append(bad);expected['invalid_date']=1
    bad=dict(rows[2]);bad.update(order_no='POS26-ERR-RANGE',order_date='01/01/2027');rows.append(bad);expected['date_out_of_range']=1
    bad=dict(rows[3]);bad.update(order_no='POS26-ERR-QTY',qty='0');rows.append(bad);expected['invalid_quantity']=1
    bad=dict(rows[4]);sku=bad['product_code'].strip().upper();bad.update(order_no='POS26-ERR-PRICE',unit_price=fmt_money(int(products[next(k for k in products if k.casefold()==sku.casefold())])*3,0));rows.append(bad);expected['price_deviation']=1
    bad=dict(rows[0]);rows.append(bad);expected['duplicate_order_sku']=1
    bad=dict(rows[5]);bad.update(order_no='POS26-ERR-MISSING',customer_code='');rows.append(bad);expected['missing_required']=1
    bad=dict(rows[6]);bad.update(order_no=source[6][0]);rows.append(bad);expected['order_already_exists']=1
    with CSV_PATH.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=HEADERS);writer.writeheader();writer.writerows(rows)
    metadata={'fixture':'pos_demo_v1','synthetic':True,'source':'AI/data/business_sql/scenario_v1/shop.sqlite',
      'source_period':'2026-09-01..2026-09-30','generated_on':'2026-12-03',
      'generated_by':'AI/scripts/build_import_fixture.py','description':'Dữ liệu mô phỏng sinh từ 20 dòng đơn hàng tháng 9/2026 của scenario_v1; các order_no hợp lệ được đổi tiền tố POS26 để không trùng đơn nguồn.',
      'input_rows':len(rows),'expected_accepted_rows':len(source),'expected_quarantine_by_reason':{k:v for k,v in expected.items() if k!='order_already_exists'},
      'expected_skipped_existing_orders':expected['order_already_exists'],'expected_duplicate_skipped':2,
      'expected_total_quarantined':sum(v for k,v in expected.items() if k!='order_already_exists'),
      'expected_accepted_revenue_vnd':sum(int(r[5])*(int(r[6])-int(r[7])) for r in source),
      'expected_accepted_quantity':sum(int(r[5]) for r in source)}
    META_PATH.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'csv':str(CSV_PATH.relative_to(ROOT)),'metadata':str(META_PATH.relative_to(ROOT)),'input_rows':len(rows),'expected_accepted':len(source),'expected_quarantine':metadata['expected_quarantine_by_reason']},ensure_ascii=False,indent=2))

if __name__=='__main__':build()
