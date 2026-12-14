"""Bounded, resumable weekly/imbuement capture rounds using the existing target queue."""
import argparse
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
from credentials import CONFIG,load_token,DEFAULT_API
from sender import request_json,APIError
from delivery_runner import active_reader,deliver
from world_context import paths_for
import tempfile
from storage import ensure_space,is_full,MESSAGE
from progress import emit,guidance_for

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('market_material_queue',HERE/'queue.py')
queue=importlib.util.module_from_spec(spec);spec.loader.exec_module(queue)
DEFAULT_DB=HERE.parents[1]/'market-collector.db'
ROUNDS=CONFIG.parent/'market-rounds'


def open_round(db,world,group,limit):
    active=db.execute('SELECT * FROM rounds WHERE world=? AND ended IS NULL',(world,)).fetchone()
    if active and not db.execute('SELECT 1 FROM attempts WHERE round_id=? AND status="pending"',(active['id'],)).fetchone():
        db.execute('UPDATE rounds SET ended=? WHERE id=?',(time.time(),active['id']));active=None
    if active and active['group_name']!=group:
        db.execute('UPDATE rounds SET ended=?,paused=1 WHERE id=?',(time.time(),active['id']));active=None
    if active:return active['id']
    paused=db.execute('SELECT r.id FROM rounds r WHERE r.world=? AND r.group_name=? AND r.paused=1 AND EXISTS(SELECT 1 FROM attempts a WHERE a.round_id=r.id AND a.status="pending") ORDER BY r.started DESC LIMIT 1',(world,group)).fetchone()
    if paused:
        db.execute('UPDATE rounds SET ended=NULL,paused=0 WHERE id=?',(paused['id'],));return paused['id']
    return queue.start(db,world,limit,group,balanced=True)


def pending(db,rid,limit):
    return [dict(r)for r in db.execute('SELECT name,item_key FROM attempts WHERE round_id=? AND status="pending" ORDER BY position LIMIT ?',(rid,limit))]


def record_report(db,world,rid,report):
    for row in report.get('items',[]):
        if row.get('status')not in ('captured','needs_review'):continue
        key=queue._canonical_name(row.get('name',''))
        old=db.execute('SELECT status FROM attempts WHERE round_id=? AND item_key=?',(rid,key)).fetchone()
        if not old or old['status']!='pending':continue
        seconds=row.get('elapsed_seconds');seconds=seconds if isinstance(seconds,(float,int))and seconds>0 else None
        queue.record(db,world,row['name'],'success'if row['status']=='captured'else'review',seconds)
    if not db.execute('SELECT 1 FROM attempts WHERE round_id=? AND status="pending"',(rid,)).fetchone():db.execute('UPDATE rounds SET ended=? WHERE id=?',(time.time(),rid))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world',default='Deslumbra');parser.add_argument('--group',choices=['all','imbuement','weekly_task','scrolls'],default='all')
    parser.add_argument('--limit',type=int,default=10);parser.add_argument('--max-minutes',type=float,default=5);parser.add_argument('--db',type=Path,default=DEFAULT_DB)
    parser.add_argument('--plan',action='store_true',help='Mostra a lista sem controlar o jogo, abrir rodada ou enviar preços.')
    args=parser.parse_args()
    if not 1<=args.limit<=100 or not 0<args.max_minutes<=60:parser.error('Use até 100 itens e duração de até 60 minutos.')
    if not queue.re.fullmatch('[A-Za-z]{2,40}',args.world):parser.error('Mundo inválido.')
    if not args.plan:
        try:ensure_space(*paths_for(args.world),ROUNDS,args.db.parent,Path(tempfile.gettempdir()))
        except OSError as error:
            if not is_full(error):raise
            emit('attention',text=guidance_for(error))
            print(str(error),file=sys.stderr);return 78
    db=queue.connect(args.db);world=args.world.casefold()
    try:
        if args.plan:
            db.execute('BEGIN IMMEDIATE')
            try:rid=open_round(db,world,args.group,args.limit);items=pending(db,rid,args.limit);print(json.dumps({'world':args.world,'group':args.group,'items':[r['name']for r in items],'limit':args.limit,'controls_client':False},ensure_ascii=False,indent=2))
            finally:db.rollback()
            return 0
        settings=json.loads(CONFIG.read_text())if CONFIG.exists()else{}
        if settings.get('automatic_upload')is not True:raise ValueError('Configure o envio pela opção 5 antes de iniciar materiais.')
        api=settings.get('api',DEFAULT_API);token=load_token(api);info=request_json(api,'/market/collector',token)
        if world not in {w.casefold()for w in info.get('worlds',[])}:raise ValueError('Credencial sem acesso ao mundo informado. Reconfigure pela opção 5.')
        if info.get('capture_catalog_version',1)<(3 if args.group in ('scrolls','all','imbuement')else 2) or info.get('timestamp_precision_seconds')!=600:raise ValueError('Aguarde a atualização do servidor para materiais com horários aproximados.')
        active_reader(api,args.world)
        with db:
            db.execute('BEGIN IMMEDIATE');rid=open_round(db,world,args.group,args.limit);items=pending(db,rid,args.limit)
        folder=ROUNDS/f'{world}-{rid}';folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        targets=folder/'targets.json';targets.write_text(json.dumps({'items':[r['name']for r in items]},ensure_ascii=False,indent=2))
        report=folder/f'query-{datetime.now().strftime("%Y%m%d-%H%M%S-%f")}.json'
        print(f'Rodada {rid} · {args.group} · {len(items)} itens. '+', '.join(r['name']for r in items),flush=True)
        cancelled=False
        try:code=subprocess.run([sys.executable,str(HERE/'client.py'),'run','--world',args.world,'--output',str(paths_for(args.world)[0]),'--items',str(targets),'--limit',str(len(items)),'--max-minutes',str(args.max_minutes),'--report',str(report)]).returncode
        except KeyboardInterrupt:code=130;cancelled=True
        if report.exists():
            with db:record_report(db,world,rid,json.loads(report.read_text()))
        print(json.dumps(queue.overview(db,world),ensure_ascii=False,indent=2),flush=True)
        if cancelled:return 130
        if code==78:
            print(MESSAGE+' O leitor e o envio não foram iniciados.',file=sys.stderr);return 78
        delivery=deliver(api,args.world)
        return code or delivery
    except (ValueError,OSError,APIError,subprocess.SubprocessError)as error:
        emit('attention',text=guidance_for(error))
        print(MESSAGE if is_full(error)else str(error),file=sys.stderr);return 78 if is_full(error)else 2
    finally:db.close()

if __name__=='__main__':raise SystemExit(main())
