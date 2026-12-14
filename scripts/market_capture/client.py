"""Operator-started, bounded Market queries in the foreground macOS Tibia client."""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import fcntl
import json
import math
from pathlib import Path
import platform
import re
import random
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

HERE=Path(__file__).resolve().parent
DEFAULT_ITEMS=['Tibia Coin','Gold Token','Silver Token']


def canonical(value):return re.sub(r'[^a-z0-9]','',value.lower()).removesuffix('s') if value.lower() in ('tibia coins','tibia coin') else re.sub(r'[^a-z0-9]','',value.lower())


def targets(path,limit):
    if not 1<=limit<=100:raise ValueError('Limite deve estar entre 1 e 100.')
    data=json.loads(path.read_text()) if path else DEFAULT_ITEMS
    rows=data.get('items') if isinstance(data,dict) else data
    if not isinstance(rows,list):raise ValueError('Informe uma lista de itens ou o targets.json da fila.')
    result=[];seen=set()
    for row in rows:
        name=row.get('name') if isinstance(row,dict) else row
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 '\-().]{0,99}",name):raise ValueError('Nome de item inválido.')
        if canonical(name) not in seen:result.append(name);seen.add(canonical(name))
    if not result:raise ValueError('Lista vazia.')
    return result[:limit]


def bounds(state):return [state[k] for k in ('x','y','width','height')]


def validate_config(config):
    if config.get('version')!=1 or not isinstance(config.get('bundle'),str):raise ValueError('Calibração inválida.')
    box=config.get('bounds')
    if not isinstance(box,list) or len(box)!=4 or any(type(v) not in (float,int) or not math.isfinite(v) for v in box) or min(box[2:])<=0:raise ValueError('Janela inválida.')
    for field in ('search','result'):
        point=config.get(field)
        if not isinstance(point,list) or len(point)!=2 or any(type(v) not in (float,int) or not math.isfinite(v) for v in point):raise ValueError('Coordenadas inválidas.')
        if not(box[0]<=point[0]<box[0]+box[2] and box[1]<=point[1]<box[1]+box[3]):raise ValueError('Ponto fora da janela.')
    return config


def check_state(config,current,pid=None):
    if current['bundle']!=config['bundle'] or bounds(current)!=config['bounds'] or pid is not None and current['pid']!=pid:raise ValueError('A janela mudou. Interrompido; refaça a calibração.')


def market_headers(ocr):
    rows=ocr.get('lines',[]);anchors=[]
    for label in ('selloffers','buyoffers','createoffer'):
        hits=[r for r in rows if canonical(r.get('text',''))==label and r.get('confidence',0)>=.8]
        if len(hits)!=1:raise ValueError('Market não reconhecido. Abra o painel com Sell Offers, Buy Offers e Create Offer visíveis.')
        anchors.append(hits[0]['box'])
    if not anchors[0]['y']<anchors[1]['y']<anchors[2]['y']:raise ValueError('Layout de Market não reconhecido.')
    return anchors


def verify_regions(ocr,config):
    sell,buy,end=market_headers(ocr)
    x,y,width,height=config['bounds']
    sx,sy=(config['search'][0]-x)/width,(config['search'][1]-y)/height
    rx,ry=(config['result'][0]-x)/width,(config['result'][1]-y)/height
    if not(0<sx<sell['x'] and end['y']<sy<1 and 0<rx<sell['x'] and buy['y']<ry<end['y']):
        raise ValueError('Calibração fora da coluna Search/Items. Nenhum controle de oferta deve ser selecionado.')


def verify_item(ocr,name,config):
    sell,buy,end=market_headers(ocr)
    # Confirm the exact first-result row, never the Search field or another list row.
    y=(config['result'][1]-config['bounds'][1])/config['bounds'][3]
    candidates=[r for r in ocr['lines'] if r.get('confidence',0)>=.8 and r['box']['x']<sell['x'] and buy['y']<r['box']['y']<end['y'] and abs(r['box']['y']+r['box']['height']/2-y)<max(.012,r['box']['height'])]
    if not any(canonical(r['text'])==canonical(name) for r in candidates):raise ValueError(f'Não foi possível confirmar a seleção de {name}. Nenhum preço publicado.')


class MacClient:
    def __init__(self,control,recognizer):self.control=control;self.recognizer=recognizer
    def state(self):return json.loads(subprocess.run([str(self.control),'inspect'],check=True,capture_output=True,text=True,timeout=10).stdout)
    def action(self,command,pid,point,name=None,expected_bounds=None):
        args=[str(self.control),command,str(pid),*[str(v)for v in point],*[str(v)for v in expected_bounds]]
        if name is not None:args.append(name)
        subprocess.run(args,check=True,timeout=15)
    def snapshot(self,path,box):
        subprocess.run(['screencapture','-x','-t','png','-R'+','.join(str(round(v)) for v in box),str(path)],check=True,timeout=15)
        if not path.is_file() or not path.stat().st_size:raise ValueError('Captura vazia. Confira a permissão de Gravação de Tela.')
    def read(self,path):return json.loads(subprocess.run([str(self.recognizer),str(path)],check=True,capture_output=True,text=True,timeout=60).stdout)


def validate_intervals(minimum,maximum):
    if any(type(v) not in (float,int) or not math.isfinite(v) for v in (minimum,maximum)) or not 0<=minimum<=maximum<=60:
        raise ValueError('Intervalos devem estar entre 0 e 60 segundos, com mínimo menor ou igual ao máximo.')


def run(client,config,items,output,world,zone,settle=2.0,max_seconds=300,sleep=time.sleep,monotonic=time.monotonic,interval_min=0,interval_max=0,choose=random.uniform):
    validate_intervals(interval_min,interval_max)
    validate_config(config);output.mkdir(parents=True,exist_ok=True)
    report={'world':world,'timezone':zone,'started_at':datetime.now(ZoneInfo(zone)).isoformat(),'items':[],'status':'running','publishes_prices':False,'interval_range_seconds':[interval_min,interval_max],'intervals':[]}
    started=monotonic();deadline=started+max_seconds;pid=None
    def guard():
        if (output/'STOP').exists():raise ValueError('Parada solicitada pelo arquivo STOP.')
        if monotonic()>=deadline:raise ValueError('Limite de duração atingido.')
        current=client.state();check_state(config,current,pid);return current
    try:
        context={'world':world.casefold(),'timezone':zone}
        marker=output/'.market-client-context.json'
        if marker.exists() and json.loads(marker.read_text())!=context:raise ValueError('Esta pasta de capturas pertence a outro mundo ou fuso. Use outra pasta.')
        if not marker.exists():marker.write_text(json.dumps(context))
        current=guard();pid=current['pid']
        for index,name in enumerate(items):
            if index and interval_max:
                delay=choose(interval_min,interval_max)
                if not math.isfinite(delay) or not interval_min<=delay<=interval_max:raise ValueError('Intervalo sorteado inválido.')
                entry={'before_item':name,'seconds':round(delay,3),'completed':False};report['intervals'].append(entry)
                print(f'Próxima consulta em {delay:.1f}s: {name}',flush=True)
                remaining=delay
                while remaining>0:
                    guard();step=min(.25,remaining);sleep(step);remaining-=step
                guard();entry['completed']=True
            item_started=monotonic();row={'name':name,'status':'pending'};report['items'].append(row)
            guard()
            with tempfile.TemporaryDirectory(prefix='market-query-') as temp:
                image=Path(temp)/'capture.png'
                client.snapshot(image,config['bounds']);verify_regions(client.read(image),config);guard()
                client.action('search',pid,config['search'],name,expected_bounds=config['bounds']);sleep(settle);guard()
                client.snapshot(image,config['bounds']);search_result=client.read(image)
                verify_regions(search_result,config);verify_item(search_result,name,config);guard()
                client.action('click',pid,config['result'],expected_bounds=config['bounds']);sleep(settle);guard()
                observed=datetime.now(ZoneInfo(zone))
                client.snapshot(image,config['bounds']);ocr=client.read(image);guard();verify_item(ocr,name,config)
                destination=output/f"Market_{observed.strftime('%Y-%m-%d_%H.%M.%S')}_{observed.microsecond:06d}.png"
                # Publish a complete file into the watched folder only after validation.
                staging=output/(destination.name+'.part');staging.write_bytes(image.read_bytes());staging.replace(destination)
                row.update(status='captured',elapsed_seconds=round(monotonic()-item_started,2),source_file=destination.name,source_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),observed_at=observed.isoformat())
                print(f'Capturado: {name}',flush=True)
        report['status']='completed'
    except KeyboardInterrupt:report['status']='interrupted';report['reason']='Interrompido pelo operador.'
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        report['status']='stopped';report['reason']=str(error)
        if report['items'] and report['items'][-1]['status']=='pending':report['items'][-1]['status']='needs_review'
    finally:
        report['finished_at']=datetime.now(ZoneInfo(zone)).isoformat()
        report['elapsed_seconds']=round(monotonic()-started,2)
        temp=output/'client-run.json.part';temp.write_text(json.dumps(report,ensure_ascii=False,indent=2));temp.replace(output/'client-run.json')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['plan','calibrate','run'])
    parser.add_argument('--config',type=Path,default=Path.home()/'Desktop/market-client.json')
    parser.add_argument('--items',type=Path)
    parser.add_argument('--limit',type=int,default=3)
    parser.add_argument('--world',default='Deslumbra')
    parser.add_argument('--timezone',default='America/Sao_Paulo')
    parser.add_argument('--output',type=Path,default=Path.home()/'Desktop/capturas-market')
    parser.add_argument('--settle',type=float,default=2)
    parser.add_argument('--interval-min',type=float,default=3,help='Pausa mínima entre itens, em segundos.')
    parser.add_argument('--interval-max',type=float,default=7,help='Pausa máxima entre itens, em segundos.')
    parser.add_argument('--max-minutes',type=float,default=5)
    args=parser.parse_args()
    try:
        items=targets(args.items,args.limit);ZoneInfo(args.timezone)
        validate_intervals(args.interval_min,args.interval_max)
        if not re.fullmatch('[A-Za-z]{2,40}',args.world):raise ValueError('Mundo inválido.')
        if not math.isfinite(args.settle) or not 1<=args.settle<=30 or not math.isfinite(args.max_minutes) or not 0<args.max_minutes<=60:raise ValueError('Informe espera entre 1 e 30 segundos e duração de até 60 minutos.')
        if args.command=='plan':
            print(json.dumps({'world':args.world,'items':items,'max_minutes':args.max_minutes,'settle_seconds':args.settle,'interval_range_seconds':[args.interval_min,args.interval_max],'controls_client':False},ensure_ascii=False,indent=2));return 0
        if platform.system()!='Darwin':raise ValueError('Controle disponível apenas no macOS.')
        lock_dir=Path.home()/'Library/Caches/TibiaTracker';lock_dir.mkdir(parents=True,exist_ok=True)
        lock=(lock_dir/'market-client.lock').open('a')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:lock.close();raise ValueError('Já existe uma rodada ou calibração do cliente aberta.')
        with lock,tempfile.TemporaryDirectory(prefix='market-client-') as temp:
            control=Path(temp)/'control';recognizer=Path(temp)/'recognize'
            for source,binary in [('client_control.swift',control),('recognize.swift',recognizer)]:subprocess.run(['xcrun','swiftc','-O',str(HERE/source),'-o',str(binary)],check=True,timeout=180)
            client=MacClient(control,recognizer)
            if args.command=='calibrate':
                points=[];initial=None
                for label in ('o centro do campo Search','o centro da primeira linha de itens (ao lado do sprite)'):
                    input(f'Abra o Market. Após Enter, volte ao Tibia e posicione o mouse sobre {label}. Você terá 5 segundos. ');time.sleep(5)
                    current=client.state()
                    if initial and (bounds(current)!=bounds(initial) or current['pid']!=initial['pid']):raise ValueError('A janela mudou durante a calibração.')
                    initial=current;points.append([current['mouseX'],current['mouseY']])
                config=validate_config({'version':1,'bundle':initial['bundle'],'bounds':bounds(initial),'search':points[0],'result':points[1]})
                with tempfile.TemporaryDirectory()as capture:
                    path=Path(capture)/'market.png';client.snapshot(path,config['bounds']);verify_regions(client.read(path),config)
                args.config.parent.mkdir(parents=True,exist_ok=True);args.config.write_text(json.dumps(config,indent=2));print(f'Calibração salva: {args.config}');return 0
            config=validate_config(json.loads(args.config.read_text()))
            if (args.output/'STOP').exists():raise ValueError('Remova o arquivo STOP para iniciar outra rodada.')
            print('Em 5 segundos, começará a rodada. Volte ao Tibia com o Market aberto. Trocar de aplicativo interrompe a rodada.',flush=True);time.sleep(5)
            report=run(client,config,items,args.output,args.world,args.timezone,args.settle,args.max_minutes*60,interval_min=args.interval_min,interval_max=args.interval_max)
            print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if report['status']=='completed'else 2
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        print(str(error),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
