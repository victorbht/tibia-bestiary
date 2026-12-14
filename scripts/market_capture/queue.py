"""Local target list and collection rounds. Does not control the Tibia client."""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sqlite3
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.services.market_capture_targets import SCROLLS,SCROLL_SOURCE
from app.services.delivery_tasks import DELIVERY_TASKS,DELIVERY_TASK_SOURCE
from app.services.item_relevance import _IMBUEMENT_GROUPS,IMBUEMENT_SOURCE,WEEKLY_TASK_SOURCE,WEEKLY_TASK_ITEMS,_canonical_name


def targets():
    rows={}
    def add(name,tag,source):
        key=_canonical_name(name)
        row=rows.setdefault(key,{'key':key,'name':name,'tags':[],'sources':[]})
        if tag not in row['tags']:row['tags'].append(tag)
        if source not in row['sources']:row['sources'].append(source)
    for name in DELIVERY_TASKS:add(name,'weekly_task',DELIVERY_TASK_SOURCE)
    for names in _IMBUEMENT_GROUPS.values():
        for name in names:
            add(name,'imbuement',IMBUEMENT_SOURCE)
            if _canonical_name(name)in WEEKLY_TASK_ITEMS:add(name,'weekly_task',DELIVERY_TASK_SOURCE if name in DELIVERY_TASKS else WEEKLY_TASK_SOURCE)
    for name in SCROLLS:
        add(name,'imbuement',SCROLL_SOURCE);add(name,'scrolls',SCROLL_SOURCE)
    for row in rows.values():
        row['priority']=0 if {'weekly_task','imbuement'}<=set(row['tags']) else 1 if 'imbuement'in row['tags']else 2
    return sorted(rows.values(),key=lambda r:(r['priority'],r['key']))


def connect(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path);db.row_factory=sqlite3.Row
    db.executescript('''
    CREATE TABLE IF NOT EXISTS rounds(id INTEGER PRIMARY KEY,world TEXT NOT NULL,started REAL NOT NULL,ended REAL);
    CREATE UNIQUE INDEX IF NOT EXISTS one_active_round ON rounds(world) WHERE ended IS NULL;
    CREATE TABLE IF NOT EXISTS attempts(round_id INTEGER REFERENCES rounds(id),position INTEGER,item_key TEXT,
      name TEXT,status TEXT NOT NULL DEFAULT 'pending',seconds REAL,finished REAL,PRIMARY KEY(round_id,item_key));
    ''')
    columns={r[1]for r in db.execute('PRAGMA table_info(rounds)')}
    if 'group_name'not in columns:db.execute("ALTER TABLE rounds ADD COLUMN group_name TEXT NOT NULL DEFAULT 'all'")
    if 'paused'not in columns:db.execute('ALTER TABLE rounds ADD COLUMN paused INTEGER NOT NULL DEFAULT 0')
    db.commit()
    return db


def overview(db,world,assumed=None):
    samples=[r[0]for r in db.execute('SELECT seconds FROM attempts a JOIN rounds r ON r.id=a.round_id WHERE r.world=? AND seconds IS NOT NULL ORDER BY finished DESC LIMIT 100',(world,))]
    measured=statistics.median(samples)if samples else None
    pace=measured if measured is not None else assumed
    active=db.execute('SELECT * FROM rounds WHERE world=? AND ended IS NULL',(world,)).fetchone()
    catalog=targets()
    result={'world':world,'targets':len(catalog),'groups':{tag:sum(tag in r['tags']for r in catalog)for tag in ('weekly_task','imbuement','scrolls')},'overlap':sum({'weekly_task','imbuement'}<=set(r['tags'])for r in catalog),'seconds_per_item':pace,'pace_source':'measured_median'if measured is not None else'operator_estimate'if pace else'unknown',
            'samples':len(samples),'estimated_full_list_seconds':math.ceil(len(targets())*pace)if pace else None,'active_round':None}
    if active:
        attempts=[dict(r)for r in db.execute('SELECT * FROM attempts WHERE round_id=? ORDER BY position',(active['id'],))]
        counts={state:sum(r['status']==state for r in attempts)for state in ('pending','success','review','failed')}
        result['active_round']={'id':active['id'],'group':active['group_name'],'counts':counts,'total':len(attempts),'elapsed_seconds':round(time.time()-active['started']),
            'recorded_seconds':round(sum(r['seconds']or 0 for r in attempts),2),'estimated_remaining_seconds':math.ceil(counts['pending']*pace)if pace else None,
            'next':next((r for r in attempts if r['status']=='pending'),None)}
    result['recent_rounds']=[dict(r)for r in db.execute('SELECT r.id,r.started,r.ended,r.group_name,r.paused,count(a.item_key) total,sum(a.status="success") successful FROM rounds r LEFT JOIN attempts a ON a.round_id=r.id WHERE r.world=? GROUP BY r.id ORDER BY r.id DESC LIMIT 10',(world,))]
    return result


def start(db,world,limit,group,balanced=False):
    if db.execute('SELECT 1 FROM rounds WHERE world=? AND ended IS NULL',(world,)).fetchone():raise ValueError('Já existe uma rodada aberta neste mundo. Continue-a ou finalize-a.')
    rows=[r for r in targets()if group=='all'or group in r['tags']]
    history={r['item_key']:r for r in db.execute('SELECT item_key,max(CASE WHEN status="success" THEN finished END) last_success,max(finished) last_attempt FROM attempts a JOIN rounds r ON r.id=a.round_id WHERE r.world=? GROUP BY item_key',(world,))}
    def order(row):
        old=history.get(row['key'])
        return (old['last_success']or 0,old['last_attempt']or 0,row['priority'],row['key'])if old else(0,0,row['priority'],row['key'])
    ordered=sorted(rows,key=order)
    if balanced and group=='all':
        selected=[];used=set()
        for index in range(min(limit,len(ordered))):
            tag=('imbuement','weekly_task')[index%2]
            row=next((r for r in ordered if r['key']not in used and tag in r['tags']),None)or next(r for r in ordered if r['key']not in used)
            selected.append(row);used.add(row['key'])
    else:selected=ordered[:limit]
    rid=db.execute('INSERT INTO rounds(world,started,group_name) VALUES(?,?,?)',(world,time.time(),group)).lastrowid
    db.executemany('INSERT INTO attempts(round_id,position,item_key,name) VALUES(?,?,?,?)',[(rid,i,r['key'],r['name'])for i,r in enumerate(selected,1)])
    return rid


def record(db,world,name,status,seconds):
    active=db.execute('SELECT id FROM rounds WHERE world=? AND ended IS NULL',(world,)).fetchone()
    if not active:raise ValueError('Nenhuma rodada aberta neste mundo.')
    row=db.execute('SELECT * FROM attempts WHERE round_id=? AND item_key=?',(active['id'],_canonical_name(name))).fetchone()
    if not row:raise ValueError('Item não pertence à rodada atual.')
    if row['status']!='pending':raise ValueError('Item já registrado nesta rodada; nenhuma alteração foi feita.')
    db.execute('UPDATE attempts SET status=?,seconds=?,finished=? WHERE round_id=? AND item_key=?',(status,seconds,time.time(),active['id'],row['item_key']))


def positive(value):
    number=float(value)
    if not math.isfinite(number)or number<=0 or number>86400:raise argparse.ArgumentTypeError('Informe segundos entre 0 e 86.400, excluindo zero.')
    return number


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=ROOT/'market-collector.db')
    parser.add_argument('--world',default='Deslumbra')
    parser.add_argument('--seconds-per-item',type=positive,help='Estimativa inicial; substituída por medições quando disponíveis.')
    commands=parser.add_subparsers(dest='command',required=True)
    export=commands.add_parser('export');export.add_argument('--output',type=Path,required=True)
    begin=commands.add_parser('start');begin.add_argument('--limit',type=int,default=20);begin.add_argument('--max-minutes',type=positive,help='Orçamento de tempo; requer ritmo medido ou --seconds-per-item.');begin.add_argument('--group',choices=['all','weekly_task','imbuement','scrolls'],default='all')
    commands.add_parser('status')
    result=commands.add_parser('record');result.add_argument('item');result.add_argument('--status',choices=['success','review','failed'],required=True);result.add_argument('--seconds',type=positive,required=True)
    commands.add_parser('finish')
    args=parser.parse_args()
    if not re.fullmatch('[A-Za-z]{2,40}',args.world):parser.error('Informe um mundo válido.')
    world=args.world.casefold()
    if args.command=='start'and not 1<=args.limit<=1000:parser.error('O limite deve estar entre 1 e 1.000 itens.')
    db=connect(args.db)
    try:
        with db:
            # Serialize read/modify operations, including concurrent CLI invocations.
            db.execute('BEGIN IMMEDIATE')
            if args.command=='start':
                limit=args.limit
                if args.max_minutes is not None:
                    pace=overview(db,world,args.seconds_per_item)['seconds_per_item']
                    if not pace:raise ValueError('Meça uma rodada ou informe --seconds-per-item para estimar o limite de tempo.')
                    limit=min(limit,math.floor(args.max_minutes*60/pace))
                    if limit<1:raise ValueError('O tempo informado não comporta um item no ritmo estimado.')
                start(db,world,limit,args.group)
            elif args.command=='record':record(db,world,args.item,args.status,args.seconds)
            elif args.command=='finish':
                if not db.execute('UPDATE rounds SET ended=?,paused=0 WHERE world=? AND ended IS NULL',(time.time(),world)).rowcount:raise ValueError('Nenhuma rodada aberta neste mundo.')
            report=overview(db,world,args.seconds_per_item)
            if args.command=='export':
                args.output.mkdir(parents=True,exist_ok=True)
                rows=targets()
                (args.output/'targets.json').write_text(json.dumps({'world':world,'items':rows,'summary':report},ensure_ascii=False,indent=2))
                with (args.output/'targets.csv').open('w',newline='',encoding='utf-8-sig')as f:
                    writer=csv.writer(f,delimiter=';');writer.writerow(['Item','Grupos','Prioridade'])
                    writer.writerows((r['name'],', '.join(r['tags']),r['priority'])for r in rows)
                report['exports']=[str(args.output/'targets.json'),str(args.output/'targets.csv')]
        print(json.dumps(report,ensure_ascii=False,indent=2));return 0
    except (ValueError,sqlite3.IntegrityError)as error:
        print(str(error),file=sys.stderr);return 2
    finally:db.close()

if __name__=='__main__':raise SystemExit(main())
