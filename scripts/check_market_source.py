"""Usage: PYTHONPATH=backend python scripts/check_market_source.py --world Yubra"""
import argparse
import json
from app.services.market_source_probe import probe_world

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Verifica disponibilidade e idade das cotações, sem gravar no banco.')
    parser.add_argument('--world', default='Yubra')
    args = parser.parse_args()
    try:
        report = probe_world(args.world)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['status'] == 'available' else 2)
