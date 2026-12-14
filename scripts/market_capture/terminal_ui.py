"""Small stdlib terminal UI with hidden logs and real subprocess progress."""
import copy
import json
import os
from pathlib import Path
from collections import deque
import shutil
import signal
import subprocess
import sys
import threading
import time
from credentials import CONFIG
from progress import PREFIX,issue_for
from run_reports import REPORTS,new_job,save_job,reconcile,Publisher,ISSUES

LAST=None


def heading(title,subtitle=''):
    print('\n'+'═'*58+'\n  TIBIA TRACKER  ·  '+title+'\n'+'─'*58)
    if subtitle:print('  '+subtitle+'\n')


def apply_event(job,event):
    kind=event.get('event')
    if kind=='start':
        existing={r['name']:r for r in job['items']}
        job['items']=[existing.get(name,{'name':name,'state':'pending','issue':None})for name in event.get('items',[])][:100]
    name=event.get('name')
    if job.get('track_discovered')and name and kind in ('read','delivery')and not any(r['name']==name for r in job['items']):job['items'].append({'name':name,'state':'captured','issue':None,'capture_hash':event.get('hash')})
    item=next((r for r in job['items']if r['name']==name),None)
    if not item:return
    if kind=='captured':item.update(state='captured',capture_hash=event.get('hash'),issue=None)
    elif kind=='item_failed':item.update(state='needs_review'if event.get('review')is True else'failed',issue=event.get('issue','capture'))
    elif kind=='read'and event.get('hash')==item.get('capture_hash')and event.get('state')=='no_offers':item.update(state='no_offers',issue=None)
    elif kind=='read'and event.get('hash')==item.get('capture_hash')and event.get('state')!='read':item.update(state='needs_review',issue='reading')
    elif kind=='delivery'and event.get('hash')==item.get('capture_hash'):
        state=event.get('state')
        if state=='availability_sent':item.update(state='no_offers',issue=None)
        elif state in ('sent','duplicate'):item.update(state=state,issue=None)
        elif state in ('needs_price_review','invalid','conflict','needs_review'):item.update(state='needs_review',issue='price'if state=='needs_price_review'else'reading')
        else:item.update(issue='connection')


def summary(job):
    counts={state:sum(i['state']==state for i in job['items'])for state in ('pending','captured','sent','duplicate','needs_review','failed','discarded','no_offers')}
    done=counts['sent']+counts['duplicate']
    heading('RESUMO DA RODADA',job['world']+' · '+{'anchors':'TC, GT e ST','imbuement':'Imbuements','weekly_task':'Weekly tasks','all':'Materiais','scrolls':'Scrolls Basic / Powerful'}.get(job['group'],job['group']))
    print(f"  ✓ Confirmados   {done:>3} / {len(job['items'])}\n  ◷ Aguardando    {counts['pending']+counts['captured']:>3}\n  ! Para revisar  {counts['needs_review']+counts['failed']:>3}\n")
    if not job['items']:print('  Nenhuma consulta foi iniciada. Abra os detalhes se precisar.\n')
    else:
        labels={'pending':'Aguardando','captured':'Aguardando envio','sent':'Enviado','duplicate':'Já registrado','needs_review':'Revisar','failed':'Não concluído','discarded':'Descartado','no_offers':'Sem ofertas visíveis'}
        for row in job['items']:print(f"  {'✓'if row['state']in ('sent','duplicate')else'·'} {row['name'][:31]:31} {labels[row['state']]}")
    if counts['no_offers']:print(f"\n  Sem ofertas visíveis: {counts['no_offers']} (observação de liquidez; ausência não vira preço zero)")
    if counts['discarded']:print(f"\n  Descartados localmente: {counts['discarded']}")
    print('\n  Os detalhes técnicos ficam disponíveis na opção D.')


def run_screen(command,world,group,api,*,record=True,discover=False,mode="collect"):
    global LAST
    job=new_job(world,group,reportable=record);job['track_discovered']=discover;job['mode']=mode;LAST=job
    REPORTS.mkdir(parents=True,exist_ok=True,mode=0o700)
    log=REPORTS/(job['run_key']+'.log');job['log_file']=str(log);save_job(job)
    publisher=Publisher(api,world)if record else None
    heading('COLETA'if mode=='collect'else'LEITURA E ENVIO'if mode=='read'else'DIAGNÓSTICO',world)
    instructions(world,mode)
    stream=log.open('w');os.chmod(log,0o600)
    env={**os.environ,'TRACKER_TERMINAL_UI':'1','PYTHONUNBUFFERED':'1'}
    process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env=env,start_new_session=True)
    lines=deque();condition=threading.Condition()
    def feed(line):
        with condition:lines.append(line);condition.notify()
    def read():
        try:
            for line in process.stdout:feed(line)
        finally:feed(None)
    worker=threading.Thread(target=read,daemon=True);worker.start()
    phase='Preparando a rodada';current='';countdown=None;ended=False;last_draw=0;last_snapshot='';frame=0
    tty=sys.stdout.isatty()and os.environ.get('TERM')!='dumb'
    try:
        while not ended or process.poll()is None:
            with condition:
                if not lines:condition.wait(.12)
                line=lines.popleft()if lines else''
            if line is None:ended=True;continue
            if line:
                stream.write(line);stream.flush()
                if line.startswith(PREFIX):
                    try:
                        event=json.loads(line[len(PREFIX):]);apply_event(job,event)
                        if event.get('event')=='phase':phase={'preparing':'Preparando o leitor','reading':'Lendo os preços','sending':'Enviando ao tracker','syncing':'Atualizando o painel'}.get(event.get('key'),'Processando')
                        elif event.get('event')=='query':phase='Consultando';current=event.get('name','')
                        elif event.get('event')=='countdown':
                            countdown=time.monotonic()+event.get('seconds',5);phase='Volte ao Tibia'
                            if tty:print('\r'+' '*(shutil.get_terminal_size((80,24)).columns-1)+'\r',end='')
                            print(f"\n  ▶ INÍCIO EM {event.get('seconds',5)} SEGUNDOS — volte ao Tibia agora.\n",flush=True)
                            last_draw=0
                        elif event.get('event')=='attention':
                            if tty:print('\r'+' '*(shutil.get_terminal_size((80,24)).columns-1)+'\r',end='')
                            print('\n  ! '+event.get('text','Verifique as orientações da ação.')+'\n',flush=True)
                            last_draw=0
                        elif event.get('event')=='captured':phase='Captura confirmada';current=event.get('name','')
                        elif event.get('event')=='delivery':phase='Enviando ao tracker';current=event.get('name','')
                    except (ValueError,TypeError):pass
            snapshot=json.dumps(job['items'],sort_keys=True)
            if snapshot!=last_snapshot:
                job['sequence']+=1;save_job(job);last_snapshot=snapshot
                if publisher:publisher.update(job)
            if time.monotonic()-last_draw>.15:
                done=sum(i['state']!='pending'for i in job['items']);total=len(job['items']);width=min(20,max(8,shutil.get_terminal_size((80,24)).columns//4));fill=int(width*done/total)if total else 0
                remaining=max(0,int(countdown-time.monotonic()+1))if countdown else 0
                label=f'{phase}'+(f' · {remaining}s'if remaining else'')+(f' · {current}'if current else'')
                label_width=max(16,min(40,shutil.get_terminal_size((80,24)).columns-width-18))
                text=f"  {'◐◓◑◒'[frame%4]} {label[:label_width]:{label_width}} [{'█'*fill}{'░'*(width-fill)}] {done}/{total}"
                if tty:print('\r'+text,end='',flush=True)
                elif line.startswith(PREFIX)and event.get('event')in ('query','phase','countdown'):print('  '+label,flush=True)
                frame+=1;last_draw=time.monotonic()
        code=process.wait()
    except KeyboardInterrupt:
        stop_process(process);code=130
    except Exception:
        stop_process(process);raise
    finally:
        stream.close()
        if tty:print()
    # Reconcile with durable receipts, not the number of screenshots or old totals.
    reconcile(job)
    job['status']='interrupted'if code==130 else'completed'if job['items']and all(i['state']in ('sent','duplicate','no_offers')for i in job['items'])else'partial'
    job['sequence']+=1;save_job(job)
    if publisher:
        publisher.update(job);busy_call('Atualizando o painel do tracker',publisher.close)
        ack=REPORTS/(job['run_key']+'.ack')
        synced=int(ack.read_text())if ack.exists()else 0
        print('  ✓ Resumo sincronizado.'if synced>=job['sequence']else'  ◷ Resumo salvo no computador. A opção 11 tenta sincronizar novamente.')
    summary(job);return code


def show_details():
    if not LAST:print('  Nenhuma rodada desta sessão.');return
    path=Path(LAST.get('log_file',''))
    if path.is_file():
        heading('DETALHES TÉCNICOS')
        text=path.read_text(errors='replace')[-30000:]
        print('\n'.join(line for line in text.splitlines()if not line.startswith(PREFIX)))
    else:print('  Não há detalhes disponíveis.')


def busy_call(label,callback):
    if not sys.stdout.isatty():print('  '+label+'…');return callback()
    result=[];errors=[]
    def work():
        try:result.append(callback())
        except BaseException as error:errors.append(error)
    thread=threading.Thread(target=work,daemon=True);thread.start();index=0
    while thread.is_alive():
        print('\r  '+'◐◓◑◒'[index%4]+' '+label+'…',end='',flush=True);thread.join(.12);index+=1
    print('\r'+' '*72+'\r',end='',flush=True)
    if errors:raise errors[0]
    return result[0]


def record_error(error,world='Deslumbra'):
    global LAST
    import traceback
    job=new_job(world,'all',reportable=False);job['status']='partial';job['sequence']+=1
    path=REPORTS/(job['run_key']+'.log')
    path.write_text(''.join(traceback.format_exception(type(error),error,error.__traceback__)));path.chmod(0o600)
    job['log_file']=str(path);save_job(job);LAST=job


def stop_process(process):
    if process.poll()is not None:return
    try:os.killpg(process.pid,signal.SIGINT)
    except ProcessLookupError:return
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        process.wait()


def instructions(world,mode='collect'):
    print('  ORIENTAÇÕES DE USO')
    print('  Mundo selecionado: '+world)
    if mode=='read':
        print('  O leitor acompanha as capturas deste mundo e envia as válidas.')
        print('  Você pode alternar janelas; esta ação não controla o jogo.')
    else:
        print('  1. Abra o Market no personagem deste mundo.')
        print('  2. Aguarde o aviso INÍCIO EM 5 SEGUNDOS e volte ao Tibia.')
        print('  3. Mantenha o Tibia em primeiro plano até a ação terminar.')
    print('  Ctrl+C interrompe a ação. Depois, Enter volta ao menu.')
    print('  As orientações ficam visíveis; somente os detalhes técnicos são ocultos.\n',flush=True)
