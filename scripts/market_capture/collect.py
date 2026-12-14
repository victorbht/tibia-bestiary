"""Read a folder of existing screenshots and submit system quotes through the API."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--world',required=True)
    parser.add_argument('--timezone',default='America/Sao_Paulo')
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--api',default='https://tibiatracker.onrender.com')
    parser.add_argument('--apply',action='store_true',help='Confirma o envio das leituras válidas como cotações comunitárias do sistema.')
    args=parser.parse_args()
    if not args.folder.is_dir():parser.error('Informe a pasta das capturas.')
    sys.path.insert(0,str(Path(__file__).parent))
    from credentials import load_token
    try:load_token(args.api)
    except (ValueError,OSError):parser.error('Configure a credencial pela opção 5 do atalho.')
    images=sorted(p for p in args.folder.iterdir()if p.is_file()and p.suffix.lower()in ('.png','.jpg','.jpeg'))
    if not images:
        print('Nenhuma captura encontrada.');return 0
    scripts=Path(__file__).parent
    result=subprocess.run([sys.executable,str(scripts/'preview.py'),'--world',args.world,'--timezone',args.timezone,
                           '--output',str(args.output),*[str(p)for p in images]])
    if result.returncode:return result.returncode
    preview=json.loads((args.output/'preview.json').read_text())
    ready=[r for r in preview['captures']if r['status']=='read']
    review=[r for r in preview['captures']if r['status']!='read']
    (args.output/'review.json').write_text(json.dumps({**preview,'captures':review},ensure_ascii=False,indent=2))
    failures=0
    for index in range(0,len(ready),25):
        batch=args.output/f'batch-{index//25+1}.json'
        batch.write_text(json.dumps({**preview,'captures':ready[index:index+25]},ensure_ascii=False,indent=2))
        command=[sys.executable,str(scripts/'upload.py'),str(batch),'--api',args.api]
        if args.apply:command.append('--apply')
        result=subprocess.run(command,capture_output=True,text=True)
        # API results are diagnostics only; authorization headers are never logged.
        report=args.output/f'result-{index//25+1}.json'
        report.write_text(result.stdout or result.stderr)
        print(json.dumps({'batch':index//25+1,'success':result.returncode==0,'report':str(report)},ensure_ascii=False))
        failures+=result.returncode!=0
    print(json.dumps({'read':len(ready),'needs_review':len(review),'failed_batches':failures,'applied':args.apply},ensure_ascii=False))
    return 2 if failures or review else 0

if __name__=='__main__':raise SystemExit(main())
