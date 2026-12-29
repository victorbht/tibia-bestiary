"""Audit public boss references; no database, translations or external requests."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.services.boss_combat_guides import combat_guide, useful_strategy
from app.services.stored_boss_references import catalog, localize_stored


def audit():
    entries=[]
    for key,entry in sorted(catalog().items()):
        reference=localize_stored(entry)
        guide=combat_guide(key,reference)
        original=reference.get('strategy')
        entries.append({'name':reference['name'],'coverage':guide['coverage'],
            'mechanics_status':guide['mechanics_status'],'scope':guide.get('scope'),
            'legacy_strategy_missing_or_placeholder':not bool(useful_strategy(original)),
            'source_url':reference['source_url'],'reviewed_at':guide['reviewed_at']})
    return {'version':1,'catalog_count':len(entries),
        'coverage':dict(Counter(e['coverage'] for e in entries)),
        'mechanics':dict(Counter(e['mechanics_status'] for e in entries)),
        'entries':entries}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report=audit()
    if args.output:args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items()if k!='entries'},ensure_ascii=False))
