"""Run offline analysis on an explicit snapshot and emit aggregate-only evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from shopbot.sales_mining import analyze_mining
from shopbot.de_audit import audit_database
from shopbot.de_reconcile import reconcile_database

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--database',required=True);p.add_argument('--start',required=True);p.add_argument('--cutoff',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    path=Path(a.database).resolve();output=Path(a.output)
    if output.exists():raise SystemExit('Output exists; preserve prior experiment')
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    audit=audit_database(path,sample_limit=0);reconciliation=reconcile_database(path)
    if not audit['passed'] or not reconciliation['passed']:raise SystemExit('Source audit/reconciliation failed; do not mine invalid records')
    report=analyze_mining(path,a.start,a.cutoff)
    report['quality_gate']=dict(audit_passed=True,audit_checks=len(audit['checks']),reconciliation_passed=True,reconciliation_checks=len(reconciliation['checks']),source_kind=audit['source']['data_kind'])
    after=hashlib.sha256(path.read_bytes()).hexdigest();assert before==after,'Snapshot changed during experiment'
    report['source']=dict(path=str(path),sha256=before,unchanged=True)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(profile=report['profile'],k=report['rfm_kmeans'].get('selected_k'),silhouette=report['rfm_kmeans'].get('silhouette'),sku_rules=len(report['apriori_sku']['rules']),category_rules=len(report['apriori_category']['rules'])),ensure_ascii=False))
