"""CLI for importing POS CSV rows into a disposable SQLite staging clone."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shopbot.sales_import import DEFAULT_SOURCE, import_sales_csv

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True,help='POS CSV file')
    parser.add_argument('--mapping',required=True,help='Source-specific JSON mapping')
    parser.add_argument('--staging',required=True,help='Safe staging name; writes AI/runtime/staging/<name>.sqlite')
    parser.add_argument('--source-db',default=str(DEFAULT_SOURCE),help='Read-only SQLite source database')
    parser.add_argument('--staging-root',help=argparse.SUPPRESS)
    args=parser.parse_args()
    options={'source_db':args.source_db}
    if args.staging_root: options['staging_root']=args.staging_root
    report=import_sales_csv(args.source,args.mapping,args.staging,**options)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
