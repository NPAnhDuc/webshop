"""Validated CSV ingestion into a disposable copy of the sales SQLite database."""
from __future__ import annotations

import csv
from contextlib import closing
import hashlib
import json
import re
import shutil
import sqlite3
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = REPO_ROOT / 'AI/data/business_sql/scenario_v1/shop.sqlite'
STAGING_ROOT = REPO_ROOT / 'AI/runtime/staging'


class ImportConfigError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def parse_date(value: str) -> str:
    text = (value or '').strip()
    formats = ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%y')
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError('invalid_date')


def parse_money_vnd(value: str) -> int:
    """Parse supported VND formats without guessing ambiguous text."""
    text = (value or '').strip().lower().replace('\xa0', '').replace(' ', '')
    if not text:
        raise ValueError('invalid_money')
    text = text.replace('vnđ', '').replace('vnd', '').replace('đ', '').replace('₫', '')
    multiplier = Decimal(1)
    if text.endswith('triệu'):
        multiplier = Decimal(1_000_000); text = text[:-5]
    elif text.endswith('tỷ'):
        multiplier = Decimal(1_000_000_000); text = text[:-3]
    elif text.endswith('tr'):
        multiplier = Decimal(1_000_000); text = text[:-2]
    if not re.fullmatch(r'[+-]?[\d.,]+', text):
        raise ValueError('invalid_money')
    # Repeated three-digit groups are thousands separators; otherwise one comma/dot
    # is a decimal point only for a scaled value such as 1.25tr.
    if re.fullmatch(r'[+-]?\d{1,3}(?:[.,]\d{3})+', text):
        normalized = text.replace('.', '').replace(',', '')
    elif multiplier != 1 and re.fullmatch(r'[+-]?\d+[.,]\d{1,2}', text):
        normalized = text.replace(',', '.')
    elif '.' not in text and ',' not in text:
        normalized = text
    else:
        raise ValueError('ambiguous_money')
    try:
        amount = Decimal(normalized) * multiplier
    except InvalidOperation as exc:
        raise ValueError('invalid_money') from exc
    if amount != amount.to_integral_value():
        raise ValueError('fractional_vnd')
    return int(amount)


def normalize_sku(value: str) -> str:
    return re.sub(r'\s+', '', (value or '')).upper()


def load_mapping(path: str | Path) -> dict[str, Any]:
    mapping = json.loads(Path(path).read_text(encoding='utf-8'))
    required = {'columns', 'date_start', 'date_end', 'channel_aliases', 'max_price_deviation_pct'}
    missing = required - mapping.keys()
    if missing:
        raise ImportConfigError('Mapping thiếu khóa: ' + ', '.join(sorted(missing)))
    if not isinstance(mapping['columns'], dict) or not isinstance(mapping['channel_aliases'], dict):
        raise ImportConfigError('Mapping columns/channel_aliases phải là object')
    date.fromisoformat(mapping['date_start']); date.fromisoformat(mapping['date_end'])
    threshold = float(mapping['max_price_deviation_pct'])
    if threshold < 0 or threshold > 5:
        raise ImportConfigError('Ngưỡng lệch giá phải trong khoảng 0..5')
    return mapping


def _staging_path(name: str, staging_root: Path) -> Path:
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', name):
        raise ValueError('Tên staging chỉ được gồm chữ, số, gạch ngang và gạch dưới')
    root = staging_root.resolve()
    path = (root / f'{name}.sqlite').resolve()
    if path.parent != root:
        raise ValueError('Đường dẫn staging không hợp lệ')
    return path


def _ensure_staging(source: Path, destination: Path, source_hash: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    created=False
    if not destination.exists():
        shutil.copy2(source, destination)
        created=True
    with closing(sqlite3.connect(destination)) as con:
        if created:
            con.execute('CREATE TABLE sales_import_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            con.execute('INSERT INTO sales_import_meta VALUES(?,?)',('source_db_sha256',source_hash))
        else:
            try:
                meta=con.execute("SELECT value FROM sales_import_meta WHERE key='source_db_sha256'").fetchone()
            except sqlite3.OperationalError as exc:
                raise ValueError('Tệp staging đã tồn tại nhưng không do sales_import tạo; không ghi tiếp') from exc
            if not meta or meta[0]!=source_hash:
                raise ValueError('Staging được tạo từ DB nguồn khác; tạo staging_name mới')
        con.executescript('''
          CREATE TABLE IF NOT EXISTS sales_import_files (
            file_sha256 TEXT PRIMARY KEY, filename TEXT NOT NULL, imported_at TEXT NOT NULL,
            row_count INTEGER NOT NULL, accepted_count INTEGER NOT NULL
          );
          CREATE TABLE IF NOT EXISTS sales_import_rows (
            file_sha256 TEXT NOT NULL, source_row INTEGER NOT NULL,
            order_id TEXT NOT NULL, day TEXT NOT NULL, channel TEXT NOT NULL,
            customer_id TEXT NOT NULL, sku TEXT NOT NULL, quantity INTEGER NOT NULL,
            unit_price_vnd INTEGER NOT NULL, discount_vnd INTEGER NOT NULL,
            revenue_vnd INTEGER NOT NULL, is_return INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(file_sha256, source_row), UNIQUE(order_id, sku)
          );
          CREATE TABLE IF NOT EXISTS sales_import_quarantine (
            file_sha256 TEXT NOT NULL, source_row INTEGER NOT NULL, reason TEXT NOT NULL,
            raw_json TEXT NOT NULL, quarantined_at TEXT NOT NULL,
            PRIMARY KEY(file_sha256, source_row)
          );
        ''')
        con.commit()


def _source_reference(source: Path):
    uri = source.resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as con:
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA query_only=ON')
        products = {str(r['sku']).casefold(): {'sku': str(r['sku']), 'price': int(r['price'] or 0)}
                    for r in con.execute('SELECT sku,price FROM products')}
        order_ids = {r[0] for r in con.execute('SELECT id FROM orders')}
    return products, order_ids


def _normalize_row(raw: dict[str, str], mapping: dict[str, Any], products: dict[str, dict[str, Any]]) -> dict[str, Any]:
    cols = mapping['columns']
    row = {canonical: (raw.get(source_name) or '').strip() for canonical, source_name in cols.items()}
    mandatory = ('order_id', 'date', 'channel', 'customer_id', 'sku', 'quantity', 'unit_price', 'discount')
    if any(not row.get(k) for k in mandatory):
        raise ValueError('missing_required')
    try:
        day = parse_date(row['date'])
    except ValueError:
        raise
    if day < mapping['date_start'] or day > mapping['date_end']:
        raise ValueError('date_out_of_range')
    sku = normalize_sku(row['sku'])
    product = products.get(sku.casefold())
    if product is None:
        raise ValueError('unknown_sku')
    try:
        quantity_decimal = Decimal(row['quantity'])
    except InvalidOperation as exc:
        raise ValueError('invalid_quantity') from exc
    if quantity_decimal != quantity_decimal.to_integral_value():
        raise ValueError('invalid_quantity')
    quantity = int(quantity_decimal)
    is_return = row.get('is_return', '').strip().lower() in ('1', 'true', 'yes', 'return', 'tra')
    if quantity <= 0 and not is_return:
        raise ValueError('invalid_quantity')
    try:
        unit_price = parse_money_vnd(row['unit_price'])
        discount = parse_money_vnd(row['discount'])
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    reference_price = product['price']
    threshold = float(mapping['max_price_deviation_pct'])
    if reference_price > 0 and abs(unit_price-reference_price)/reference_price > threshold:
        raise ValueError('price_deviation')
    if discount < 0 or discount > unit_price:
        raise ValueError('invalid_discount')
    alias_key = row['channel'].strip().lower()
    channels = {str(k).strip().lower(): str(v).strip().lower() for k,v in mapping['channel_aliases'].items()}
    if alias_key not in channels:
        raise ValueError('unknown_channel')
    canonical_sku = product['sku'].upper()
    revenue = abs(quantity) * (unit_price-discount)
    if is_return:
        revenue = -revenue
    return {'order_id': row['order_id'], 'day':day, 'channel':channels[alias_key],
            'customer_id':row['customer_id'], 'sku':canonical_sku, 'quantity':quantity,
            'unit_price_vnd':unit_price, 'discount_vnd':discount,
            'revenue_vnd':revenue, 'raw_revenue_vnd':revenue, 'is_return':int(is_return)}


def import_sales_csv(source_csv: str | Path, mapping_file: str | Path, staging_name: str,
                     *, source_db: str | Path = DEFAULT_SOURCE, staging_root: str | Path = STAGING_ROOT) -> dict[str, Any]:
    csv_path=Path(source_csv).resolve(); source=Path(source_db).resolve(); mapping=load_mapping(mapping_file)
    if not csv_path.is_file() or not source.is_file(): raise FileNotFoundError('Không tìm thấy CSV hoặc DB nguồn')
    source_hash_before=sha256_file(source); file_hash=sha256_file(csv_path)
    staging=_staging_path(staging_name,Path(staging_root)); _ensure_staging(source,staging,source_hash_before)
    products,existing_order_ids=_source_reference(source)
    counts=Counter(); examples=defaultdict(list); accepted=[]; quarantine=[]; seen_pairs=set()
    with closing(sqlite3.connect(staging)) as db:
        db.row_factory=sqlite3.Row
        existing_order_ids.update(r[0] for r in db.execute('SELECT DISTINCT order_id FROM sales_import_rows'))
        if db.execute('SELECT 1 FROM sales_import_files WHERE file_sha256=?',(file_hash,)).fetchone():
            source_hash_after=sha256_file(source)
            if source_hash_before!=source_hash_after: raise RuntimeError('DB nguồn thay đổi trong lúc chạy')
            return _empty_report(csv_path,staging,file_hash,source_hash_before,source_hash_after,already_imported=True)
        with csv_path.open('r',encoding='utf-8-sig',newline='') as stream:
            for row_number,raw in enumerate(csv.DictReader(stream),start=2):
                counts['input']+=1
                try:
                    normalized=_normalize_row(raw,mapping,products)
                    if normalized['order_id'] in existing_order_ids:
                        counts['skipped_existing_order']+=1
                        if len(examples['order_already_exists'])<3: examples['order_already_exists'].append({'row':row_number,'reason':'order_already_exists'})
                        continue
                    pair=(normalized['order_id'],normalized['sku'])
                    if pair in seen_pairs or db.execute('SELECT 1 FROM sales_import_rows WHERE order_id=? AND sku=?',pair).fetchone():
                        raise ValueError('duplicate_order_sku')
                    seen_pairs.add(pair)
                    normalized['source_row']=row_number
                    accepted.append(normalized)
                except ValueError as exc:
                    reason=str(exc)
                    counts['quarantine']+=1; counts['quarantine:'+reason]+=1
                    quarantine.append((file_hash,row_number,reason,json.dumps(raw,ensure_ascii=False),datetime.now(timezone.utc).isoformat()))
                    if len(examples[reason])<3: examples[reason].append({'row':row_number,'reason':reason})
        raw_total=sum(r['raw_revenue_vnd'] for r in accepted)
        db.execute('BEGIN')
        for r in accepted:
            db.execute('''INSERT INTO sales_import_rows(file_sha256,source_row,order_id,day,channel,customer_id,sku,quantity,unit_price_vnd,discount_vnd,revenue_vnd,is_return)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',(file_hash,r['source_row'],r['order_id'],r['day'],r['channel'],r['customer_id'],r['sku'],r['quantity'],r['unit_price_vnd'],r['discount_vnd'],r['revenue_vnd'],r['is_return']))
        db.executemany('INSERT INTO sales_import_quarantine VALUES(?,?,?,?,?)',quarantine)
        db.execute('INSERT INTO sales_import_files VALUES(?,?,?,?,?)',(file_hash,csv_path.name,datetime.now(timezone.utc).isoformat(),counts['input'],len(accepted)))
        db.commit()
    source_hash_after=sha256_file(source)
    if source_hash_before!=source_hash_after: raise RuntimeError('DB nguồn thay đổi trong lúc chạy')
    counts['accepted']=len(accepted); counts['duplicate_skipped']=counts['quarantine:duplicate_order_sku']+counts['skipped_existing_order']
    return {'source_file':csv_path.name,'file_sha256':file_hash,'staging_db':str(staging),
            'source_db_sha256_before':source_hash_before,'source_db_sha256_after':source_hash_after,
            'input_rows':counts['input'],'accepted_rows':len(accepted),'quarantined_rows':counts['quarantine'],
            'quarantine_by_reason':{k.split(':',1)[1]:v for k,v in counts.items() if k.startswith('quarantine:')},
            'skipped_existing_orders':counts['skipped_existing_order'],'skipped_duplicates':counts['duplicate_skipped'],
            'already_imported':False,'accepted_revenue_before_normalization_vnd':raw_total,
            'accepted_revenue_after_normalization_vnd':sum(r['revenue_vnd'] for r in accepted),
            'accepted_quantity_before_normalization':sum(r['quantity'] for r in accepted),
            'accepted_quantity_after_normalization':sum(r['quantity'] for r in accepted),
            'examples':dict(examples)}


def _empty_report(csv_path,staging,file_hash,before,after,already_imported):
    return {'source_file':csv_path.name,'file_sha256':file_hash,'staging_db':str(staging),
            'source_db_sha256_before':before,'source_db_sha256_after':after,'input_rows':0,
            'accepted_rows':0,'quarantined_rows':0,'quarantine_by_reason':{},'skipped_existing_orders':0,
            'skipped_duplicates':0,'already_imported':already_imported,'accepted_revenue_before_normalization_vnd':0,
            'accepted_revenue_after_normalization_vnd':0,'accepted_quantity_before_normalization':0,
            'accepted_quantity_after_normalization':0,'examples':{}}
