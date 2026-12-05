"""Offline sales CSV ingestion tests; each import writes only to a temp staging clone."""
from __future__ import annotations
import csv, hashlib, importlib.util, json, shutil, sys, tempfile, unittest
from contextlib import closing
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'AI'))
from shopbot.sales_import import import_sales_csv, parse_date, parse_money_vnd, normalize_sku, _normalize_row, load_mapping

FIXTURE=ROOT/'AI/data/import_fixtures/pos_demo_v1.csv'
METADATA=ROOT/'AI/data/import_fixtures/pos_demo_v1.json'
MAPPING=ROOT/'AI/data/import_mappings/pos_demo_v1.json'
SOURCE=ROOT/'AI/data/business_sql/scenario_v1/shop.sqlite'

class SalesImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script=ROOT/'AI/scripts/build_import_fixture.py'
        spec=importlib.util.spec_from_file_location('build_import_fixture',script)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.build()

    def test_dates_money_and_sku_normalize(self):
        self.assertEqual(parse_date('31/12/2025'),'2025-12-31')
        self.assertEqual(parse_date('2026-01-02'),'2026-01-02')
        self.assertEqual(parse_date('31-12-25'),'2025-12-31')
        self.assertEqual(parse_money_vnd('1.250.000đ'),1_250_000)
        self.assertEqual(parse_money_vnd('1,250,000 VND'),1_250_000)
        self.assertEqual(parse_money_vnd('1.25tr'),1_250_000)
        self.assertEqual(parse_money_vnd('1250000'),1_250_000)
        self.assertEqual(normalize_sku(' ab c 12 '),'ABC12')

    def test_invalid_quantity_requires_return_flag(self):
        import sqlite3
        mapping=load_mapping(MAPPING)
        with closing(sqlite3.connect(SOURCE.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            sku,price=db.execute('SELECT sku,price FROM products LIMIT 1').fetchone()
        products={sku.casefold():{'sku':sku,'price':price}}
        raw={'order_no':'X','order_date':'2026-09-01','sales_channel':'online','customer_code':'C','product_code':sku,'qty':'-1','unit_price':str(price),'discount':'0','return_flag':'false'}
        with self.assertRaisesRegex(ValueError,'invalid_quantity'):
            _normalize_row(raw,mapping,products)
        raw['return_flag']='true'
        self.assertTrue(_normalize_row(raw,mapping,products)['is_return'])
        raw['qty']='0'
        self.assertEqual(_normalize_row(raw,mapping,products)['quantity'],0)

    def _run_fixture(self, root):
        before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        report=import_sales_csv(FIXTURE,MAPPING,'test-import',source_db=SOURCE,staging_root=root)
        after=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        self.assertEqual(before,after)
        self.assertEqual(report['source_db_sha256_before'],before)
        self.assertEqual(report['source_db_sha256_after'],after)
        return report

    def test_quarantine_reasons_and_reconciliation_match_fixture_manifest(self):
        metadata=json.loads(METADATA.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            report=self._run_fixture(Path(tmp))
            self.assertEqual(report['accepted_rows'],metadata['expected_accepted_rows'])
            self.assertEqual(report['quarantined_rows'],metadata['expected_total_quarantined'])
            self.assertEqual(report['quarantine_by_reason'],metadata['expected_quarantine_by_reason'])
            self.assertEqual(report['skipped_existing_orders'],metadata['expected_skipped_existing_orders'])
            self.assertEqual(report['skipped_duplicates'],metadata['expected_duplicate_skipped'])
            self.assertEqual(report['accepted_revenue_before_normalization_vnd'],metadata['expected_accepted_revenue_vnd'])
            self.assertEqual(report['accepted_revenue_after_normalization_vnd'],metadata['expected_accepted_revenue_vnd'])
            self.assertEqual(report['accepted_quantity_after_normalization'],metadata['expected_accepted_quantity'])
            import sqlite3
            with closing(sqlite3.connect(Path(report['staging_db']))) as db:
                stored=db.execute('SELECT reason,COUNT(*) FROM sales_import_quarantine GROUP BY reason ORDER BY reason').fetchall()
                self.assertEqual(dict(stored),metadata['expected_quarantine_by_reason'])

    def test_reimport_same_content_is_idempotent(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            first=self._run_fixture(root)
            second=import_sales_csv(FIXTURE,MAPPING,'test-import',source_db=SOURCE,staging_root=root)
            self.assertTrue(second['already_imported'])
            self.assertEqual(second['accepted_rows'],0)
            self.assertEqual(second['input_rows'],0)
            with closing(sqlite3.connect(root/'test-import.sqlite')) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM sales_import_rows').fetchone()[0],first['accepted_rows'])

    def test_new_import_rows_are_canonical_and_source_orders_unchanged(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            self._run_fixture(Path(tmp))
            with closing(sqlite3.connect(Path(tmp)/'test-import.sqlite')) as db:
                row=db.execute('SELECT day,channel,sku,quantity FROM sales_import_rows ORDER BY source_row LIMIT 1').fetchone()
                self.assertEqual(len(row[2]),64)
                self.assertEqual(row[2],row[2].upper())
                self.assertIn(row[1],('store','website','social'))
                self.assertTrue(row[0].startswith('2026-09-'))

    def test_cli_runs_without_touching_default_staging_path(self):
        script=ROOT/'AI/scripts/import_sales_csv.py'
        with tempfile.TemporaryDirectory() as tmp:
            run=subprocess.run([sys.executable,'-B',str(script),'--source',str(FIXTURE),'--mapping',str(MAPPING),
                '--staging','cli-check','--source-db',str(SOURCE),'--staging-root',tmp],
                cwd=ROOT,capture_output=True,text=True,check=True)
            report=json.loads(run.stdout)
            self.assertEqual(report['accepted_rows'],20)
            self.assertEqual(report['quarantined_rows'],7)
            self.assertEqual(report['skipped_existing_orders'],1)

if __name__=='__main__':unittest.main()
