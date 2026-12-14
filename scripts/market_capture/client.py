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
import os
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
DEFAULT_ITEMS=['Tibia Coin','Gold Token','Silver Token']
sys.path.insert(0,str(HERE.parents[1]/'backend'))
from app.services.market_selection import result_items,matching_item
from world_context import paths_for
from progress import emit,issue_for,guidance_for
from storage import ensure_space,StorageError,RUNTIME_RESERVE,is_full,MESSAGE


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


def calibration_points(client):
    points=[];initial=None
    print('\n  CALIBRAÇÃO DO MARKET · 2 ETAPAS',flush=True)
    print('  Abra o Market com um item pesquisado na lista. Não mova a janela.',flush=True)
    for step,label in enumerate(('o centro do campo Search','o nome da primeira linha de itens, ao lado do sprite'),1):
        print(f'\n  ETAPA {step}/2 — Posicione o mouse sobre {label}.',flush=True)
        print('  Pressione Enter aqui. Depois, volte ao Tibia e mantenha o mouse nesse ponto.',flush=True)
        input()
        print('  ▶ CAPTURA EM 5 SEGUNDOS — volte ao Tibia agora.',flush=True)
        time.sleep(5)
        current=client.state()
        if initial and (bounds(current)!=bounds(initial) or current['pid']!=initial['pid']):raise ValueError('A janela mudou durante a calibração.')
        initial=current;points.append([current['mouseX'],current['mouseY']])
        print(f'  ✓ Ponto {step}/2 registrado.',flush=True)
        if step==1:print('  Volte ao Terminal para iniciar a segunda etapa.',flush=True)
    print('\n  Validando os pontos do Market…',flush=True)
    return initial,points


def check_state(config,current,pid=None):
    if current['bundle']!=config['bundle'] or bounds(current)!=config['bounds'] or pid is not None and current['pid']!=pid:raise ValueError('A janela mudou. Interrompido; refaça a calibração.')


def heading_matches(ocr,label):
    hits=[]
    for row in ocr.get('lines',[]):
        if canonical(row.get('text',''))!=label or row.get('confidence',0)<.8:continue
        # Multiple OCR passes can report the same physical label; another panel remains ambiguous.
        match=next((i for i,old in enumerate(hits)if abs(old['box']['x']-row['box']['x'])<.01 and abs(old['box']['y']-row['box']['y'])<.008),None)
        if match is None:hits.append(row)
        elif row['confidence']>hits[match]['confidence']:hits[match]=row
    return hits


def market_headers(ocr):
    anchors=[]
    for label in ('selloffers','buyoffers','createoffer'):
        hits=heading_matches(ocr,label)
        if len(hits)!=1:
            title={'selloffers':'Sell Offers','buyoffers':'Buy Offers','createoffer':'Create Offer'}[label]
            reason='não reconhecido com confiança suficiente'if not hits else'foi reconhecido em mais de uma posição'
            raise ValueError(f'Market não reconhecido: {title} {reason}. Mantenha os três cabeçalhos visíveis.')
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


def list_items(ocr):
    sell,buy,end=market_headers(ocr)
    return result_items(ocr,sell['x'],buy['y'],end['y'])


class ItemRecognitionError(ValueError):
    """This item is uncertain; a verified Market may proceed to the next query."""


def locate_item(ocr,name,config):
    rows=[r for r in list_items(ocr)if canonical(r['name'])==canonical(name)]
    if len(rows)!=1:raise ItemRecognitionError(f'Não foi possível localizar o nome exato de {name} na lista de resultados. Nenhum preço publicado.')
    b=rows[0]['box']
    return [config['result'][0],config['bounds'][1]+(b['y']+b['height']/2)*config['bounds'][3]]


def verify_item(ocr,name,config,point=None):
    y=((point or config['result'])[1]-config['bounds'][1])/config['bounds'][3]
    if len(matching_item(list_items(ocr),name,y))!=1:raise ItemRecognitionError(f'Não foi possível confirmar a seleção de {name}. Nenhum preço publicado.')


class MacClient:
    def __init__(self,control,recognizer):self.control=control;self.recognizer=recognizer
    def permissions(self):return json.loads(subprocess.run([str(self.control),'permissions'],check=True,capture_output=True,text=True,timeout=10).stdout)
    def state(self):return json.loads(subprocess.run([str(self.control),'inspect'],check=True,capture_output=True,text=True,timeout=10).stdout)
    def action(self,command,pid,point,name=None,expected_bounds=None):
        args=[str(self.control),command,str(pid),*[str(v)for v in point],*[str(v)for v in expected_bounds]]
        if name is not None:args.append(name)
        subprocess.run(args,check=True,timeout=15)
    def snapshot(self,path,box):
        subprocess.run(['screencapture','-x','-t','png','-R'+','.join(str(round(v)) for v in box),str(path)],check=True,timeout=15)
        if not path.is_file() or not path.stat().st_size:raise ValueError('Captura vazia. Confira a permissão de Gravação de Tela.')
    def read(self,path):return json.loads(subprocess.run([str(self.recognizer),str(path)],check=True,capture_output=True,text=True,timeout=60).stdout)


def save_diagnostic(folder,image,ocr,error=None):
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    files={'ocr.json':json.dumps(ocr,ensure_ascii=False,indent=2).encode(),
           'report.json':json.dumps({'error':str(error)if error else None,'width':ocr.get('width'),'height':ocr.get('height'),
            'headers':{name:[{'text':row['text'],'confidence':row.get('confidence'),'box':row.get('box')}for row in ocr.get('lines',[])if canonical(row.get('text',''))==name]for name in ('selloffers','buyoffers','createoffer')}},ensure_ascii=False,indent=2).encode()}
    if image.exists():files['capture.png']=image.read_bytes()
    for name,data in files.items():
        target=folder/name
        with tempfile.NamedTemporaryFile(dir=folder,delete=False,prefix='diagnostic-')as stream:
            temporary=Path(stream.name);stream.write(data)
        os.chmod(temporary,0o600);temporary.replace(target)
    return folder/'report.json'


def validate_calibration(client,config,diagnostics):
    with tempfile.TemporaryDirectory(prefix='market-calibration-')as temp:
        image=Path(temp)/'capture.png';ocr={}
        try:
            client.snapshot(image,config['bounds']);ocr=client.read(image);verify_regions(ocr,config)
        except (ValueError,OSError,subprocess.SubprocessError)as error:
            report=save_diagnostic(diagnostics,image,ocr,error)
            raise ValueError(f'{error}\nDiagnóstico salvo neste Mac: {report}\nA imagem e o texto reconhecido não foram enviados ao tracker.')from error


def validate_intervals(minimum,maximum):
    if any(type(v) not in (float,int) or not math.isfinite(v) for v in (minimum,maximum)) or not 0<=minimum<=maximum<=60:
        raise ValueError('Intervalos devem estar entre 0 e 60 segundos, com mínimo menor ou igual ao máximo.')


def run(client,config,items,output,world,zone,settle=2.0,max_seconds=300,sleep=time.sleep,monotonic=time.monotonic,interval_min=0,interval_max=0,choose=random.uniform,diagnostics=None,report_path=None):
    validate_intervals(interval_min,interval_max)
    validate_config(config);output.mkdir(parents=True,exist_ok=True)
    report={'world':world,'timezone':zone,'started_at':datetime.now(ZoneInfo(zone)).isoformat(),'items':[],'status':'running','publishes_prices':False,'interval_range_seconds':[interval_min,interval_max],'intervals':[]}
    emit('start',items=items)
    started=monotonic();deadline=started+max_seconds;pid=None
    def guard():
        if (output/'STOP').exists():raise ValueError('Parada solicitada pelo arquivo STOP.')
        if monotonic()>=deadline:raise ValueError('Limite de duração atingido.')
        ensure_space(output,report_path.parent if report_path else output,Path(tempfile.gettempdir()),minimum=RUNTIME_RESERVE)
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
            emit('query',name=name,index=index+1,total=len(items))
            item_started=monotonic();row={'name':name,'status':'pending'};report['items'].append(row)
            guard()
            with tempfile.TemporaryDirectory(prefix='market-query-') as temp:
                image=Path(temp)/'capture.png';ocr={};stage='before_search'
                try:
                    client.snapshot(image,config['bounds']);ocr=client.read(image);verify_regions(ocr,config);guard()
                    stage='typing_search'
                    client.action('search',pid,config['search'],name,expected_bounds=config['bounds']);sleep(settle);guard()
                    stage='search_result'
                    client.snapshot(image,config['bounds']);ocr=client.read(image)
                    verify_regions(ocr,config);point=locate_item(ocr,name,config);guard()
                    stage='selecting_result'
                    client.action('click',pid,point,expected_bounds=config['bounds']);sleep(settle);guard()
                    stage='selected_item';observed=datetime.now(ZoneInfo(zone))
                    client.snapshot(image,config['bounds']);ocr=client.read(image);guard();verify_item(ocr,name,config,point)
                except ItemRecognitionError as error:
                    # Only a per-item mismatch is recoverable. Recheck foreground,
                    # bounds, STOP, deadline, disk space and Market before continuing.
                    guard();verify_regions(ocr,config)
                    if diagnostics is not None:
                        folder=diagnostics/datetime.now(ZoneInfo(zone)).strftime('%Y%m%d-%H%M%S-%f')
                        path=save_diagnostic(folder,image,ocr,error)
                        row['diagnostic_report']=str(path)
                    row.update(status='needs_review',failed_stage=stage,elapsed_seconds=round(monotonic()-item_started,2))
                    emit('item_failed',name=name,issue='selection',review=True)
                    print(f'Para revisar: {name}. Seguindo para o próximo item.',flush=True)
                    continue
                except (ValueError,OSError,subprocess.SubprocessError)as error:
                    if diagnostics is not None and not is_full(error):
                        folder=diagnostics/datetime.now(ZoneInfo(zone)).strftime('%Y%m%d-%H%M%S-%f')
                        path=save_diagnostic(folder,image,ocr,error)
                        row.update(failed_stage=stage,diagnostic_report=str(path))
                        print(f'Diagnóstico local da falha: {path}',flush=True)
                    raise
                destination=output/f"Market_{observed.strftime('%Y-%m-%d_%H.%M.%S')}_{observed.microsecond:06d}.png"
                # Publish a complete file into the watched folder only after validation.
                raw=image.read_bytes();digest=hashlib.sha256(raw).hexdigest()
                manifest=destination.with_suffix('.selection.json')
                metadata={'source_sha256':digest,'world':world.casefold(),'selection':{'name':name,'y':(point[1]-config['bounds'][1])/config['bounds'][3]}}
                manifest_temp=manifest.with_name(manifest.name+'.part');staging=output/(destination.name+'.part')
                try:
                    manifest_temp.write_text(json.dumps(metadata));manifest_temp.replace(manifest)
                    staging.write_bytes(raw);staging.replace(destination)
                finally:
                    for temporary in (manifest_temp,staging):
                        try:temporary.unlink(missing_ok=True)
                        except OSError:pass
                row.update(status='captured',elapsed_seconds=round(monotonic()-item_started,2),source_file=destination.name,source_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),observed_at=observed.isoformat())
                emit('captured',name=name,hash=digest)
                print(f'Capturado: {name}',flush=True)
        report['status']='partial'if any(r['status']=='needs_review'for r in report['items'])else'completed'
    except KeyboardInterrupt:report['status']='interrupted';report['reason']='Interrompido pelo operador.'
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        report['status']='stopped';report['reason']=MESSAGE if is_full(error)else str(error)
        if is_full(error):report['error_code']='storage_full'
        if report['items'] and report['items'][-1]['status']=='pending':
            emit('item_failed',name=report['items'][-1]['name'],issue=issue_for(error))
            report['items'][-1].update(status='pending'if is_full(error)else'needs_review',elapsed_seconds=round(monotonic()-item_started,2))
    finally:
        report['finished_at']=datetime.now(ZoneInfo(zone)).isoformat()
        report['elapsed_seconds']=round(monotonic()-started,2)
        destination=report_path or output/'client-run.json'
        temp=destination.with_name(destination.name+'.part')
        try:
            destination.parent.mkdir(parents=True,exist_ok=True)
            temp.write_text(json.dumps(report,ensure_ascii=False,indent=2));temp.replace(destination)
        except OSError as error:
            if not is_full(error):raise
            report.update(status='stopped',reason=MESSAGE,error_code='storage_full')
            print(MESSAGE+' Não foi possível salvar o relatório local.',file=sys.stderr,flush=True)
            try:temp.unlink(missing_ok=True)
            except OSError:pass
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['plan','calibrate','diagnose','run'])
    parser.add_argument('--config',type=Path,default=Path.home()/'Desktop/market-client.json')
    parser.add_argument('--items',type=Path)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--limit',type=int,default=3)
    parser.add_argument('--world',default='Deslumbra')
    parser.add_argument('--timezone',default='America/Sao_Paulo')
    parser.add_argument('--output',type=Path,default=None)
    parser.add_argument('--diagnostics',type=Path,default=Path.home()/'Desktop/market-client-diagnostics')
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
        args.output=args.output or paths_for(args.world)[0]
        if args.command=='plan':
            print(json.dumps({'world':args.world,'items':items,'max_minutes':args.max_minutes,'settle_seconds':args.settle,'interval_range_seconds':[args.interval_min,args.interval_max],'controls_client':False},ensure_ascii=False,indent=2));return 0
        if platform.system()!='Darwin':raise ValueError('Controle disponível apenas no macOS.')
        ensure_space(args.output,args.report.parent if args.report else args.output,args.diagnostics,Path(tempfile.gettempdir()))
        emit('phase',key='preparing')
        lock_dir=Path.home()/'Library/Caches/TibiaTracker';lock_dir.mkdir(parents=True,exist_ok=True)
        lock=(lock_dir/'market-client.lock').open('a')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:lock.close();raise ValueError('Já existe uma rodada ou calibração do cliente aberta.')
        with lock,tempfile.TemporaryDirectory(prefix='market-client-') as temp:
            control=Path(temp)/'control';recognizer=Path(temp)/'recognize'
            for source,binary in [('client_control.swift',control),('recognize.swift',recognizer)]:subprocess.run(['xcrun','swiftc','-O',str(HERE/source),'-o',str(binary)],check=True,timeout=180)
            client=MacClient(control,recognizer)
            permissions=client.permissions()
            if not permissions.get('screen_capture'):
                raise ValueError('Permissão de Gravação de Tela ausente. Em Ajustes do Sistema → Privacidade e Segurança → Gravação de Tela, autorize o Terminal. Encerre e reabra o Terminal após a alteração, se solicitado pelo macOS.')
            if args.command=='diagnose':
                emit('countdown',seconds=5)
                print('Em 5 segundos, será feita uma captura de diagnóstico. Volte ao Tibia com o Market aberto. Nenhum clique ou tecla será enviado.',flush=True);time.sleep(5)
                current=client.state()
                with tempfile.TemporaryDirectory()as temp:
                    image=Path(temp)/'capture.png';ocr={};failure=None
                    try:client.snapshot(image,bounds(current));ocr=client.read(image);market_headers(ocr)
                    except (ValueError,OSError,subprocess.SubprocessError)as error:failure=error
                    report=save_diagnostic(args.diagnostics,image,ocr,failure)
                    print(f'Diagnóstico local: {report}\n'+(str(failure)if failure else'Market reconhecido. Nenhuma ação executada no jogo.'))
                    return 2 if failure else 0
            if args.command=='calibrate':
                initial,points=calibration_points(client)
                config=validate_config({'version':1,'bundle':initial['bundle'],'bounds':bounds(initial),'search':points[0],'result':points[1]})
                validate_calibration(client,config,args.diagnostics)
                args.config.parent.mkdir(parents=True,exist_ok=True);args.config.write_text(json.dumps(config,indent=2));print(f'Calibração salva: {args.config}');return 0
            config=validate_config(json.loads(args.config.read_text()))
            if (args.output/'STOP').exists():raise ValueError('Remova o arquivo STOP para iniciar outra rodada.')
            emit('countdown',seconds=5)
            print('Em 5 segundos, começará a rodada. Volte ao Tibia com o Market aberto. Trocar de aplicativo interrompe a rodada.',flush=True);time.sleep(5)
            report=run(client,config,items,args.output,args.world,args.timezone,args.settle,args.max_minutes*60,interval_min=args.interval_min,interval_max=args.interval_max,diagnostics=args.diagnostics,report_path=args.report)
            print(json.dumps(report,ensure_ascii=False,indent=2));return 78 if report.get('error_code')=='storage_full'else 0 if report['status']=='completed'else 2
    except (ValueError,OSError,subprocess.SubprocessError) as error:
        emit('attention',text=guidance_for(error))
        print(MESSAGE if is_full(error)else str(error),file=sys.stderr);return 78 if is_full(error)else 2

if __name__=='__main__':raise SystemExit(main())
