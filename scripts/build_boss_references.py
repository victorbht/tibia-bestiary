"""Maintenance only: publish Portuguese reference snapshots, outside the web runtime."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.services.boss_details import _cached_details
from app.services.boss_translation import localize_boss_details
from app.services.reference_language import translation_key


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('names',type=Path,help='JSON array of public boss names')
    p.add_argument('--output',type=Path,default=ROOT/'backend/app/data/boss_references_pt.json')
    p.add_argument('--sources',type=Path,default=Path('/tmp/tibia-boss-sources.json'))
    p.add_argument('--source-only',action='store_true')
    p.add_argument('--retry-partial',action='store_true')
    p.add_argument('--workers',type=int,choices=range(1,5),default=3)
    args=p.parse_args();names=json.loads(args.names.read_text());lock=threading.Lock()
    sources=json.loads(args.sources.read_text())if args.sources.exists()else{}
    published=json.loads(args.output.read_text())if args.output.exists()else{'version':1,'language':'pt-BR','bosses':{}}
    failures=[]
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
    def prepare(name):
        key=name.casefold()
        if key in published['bosses'] and not args.source_only and not(args.retry_partial and published['bosses'][key].get('pending_fields')):return 'kept',name
        with lock:source=sources.get(key)
        if source is None:
            for attempt in range(2):
                try:details,terms=_cached_details(name,0);break
                except OSError:
                    if attempt:raise
                    time.sleep(1)
            source={'reference':details,'terms':terms}
            with lock:sources[key]=source;save(args.sources,sources)
        if args.source_only:return 'source',name
        previous=published['bosses'].get(key,{})
        cached={translation_key(source['reference'][field],source['terms']):value for field,value in previous.get('portuguese',{}).items() if source['reference'].get(field)}
        result=localize_boss_details(source['reference'],source['terms'],cached=cached)
        entry={**source,'portuguese':{k:result[k]for k in result['translated_fields']},'prepared_at':datetime.now(timezone.utc).isoformat(),
               'translation_method':'offline_machine_translation','pending_fields':result['untranslated_fields']}
        with lock:published['bosses'][key]=entry;save(args.output,published)
        return 'saved'if not result['untranslated_fields']else'partial',name
    with ThreadPoolExecutor(max_workers=args.workers)as pool:
        jobs={pool.submit(prepare,name):name for name in names}
        for job in as_completed(jobs):
            try:status,name=job.result();print(status,name,flush=True)
            except Exception as error:failures.append({'name':jobs[job],'error':type(error).__name__});print('failed',jobs[job],type(error).__name__,flush=True)
    report={'requested':len(names),'sources':len(sources),'published':len(published['bosses']),'failures':failures}
    save(args.output.with_name('boss-reference-build-report.json'),report)
    print(json.dumps(report));return 2 if failures else 0

if __name__=='__main__':raise SystemExit(main())
