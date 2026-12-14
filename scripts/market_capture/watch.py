"""Watch an existing screenshot folder. All recognition runs locally on macOS."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError

sys.path.insert(0,str(Path(__file__).parent))
from preview import read_capture,render,PARSER_VERSION
from world_context import paths_for
from storage import ensure_space,RUNTIME_RESERVE,is_full,MESSAGE
from cleanup import cleanup_confirmed
from progress import emit
from collector_commands import DISCARD_COMMANDS_VERSION


class FolderReader:
    def __init__(self,folder,output,world,zone,binary,sender=None):
        self.folder=folder.resolve();self.output=output.resolve();self.world=world;self.zone=zone;self.binary=binary;self.sender=sender
        self.output.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.output/'watch.db')
        self.db.execute('CREATE TABLE IF NOT EXISTS settings(value TEXT NOT NULL)')
        context=json.dumps([str(self.folder),world.casefold(),zone])
        old=self.db.execute('SELECT value FROM settings').fetchone()
        if old and old[0]!=context:
            self.db.close();raise ValueError('Esta pasta de resultados pertence a outra pasta, mundo ou fuso. Use outra saída.')
        if not old:self.db.execute('INSERT INTO settings VALUES(?)',(context,))
        self.db.execute('CREATE TABLE IF NOT EXISTS captures(hash TEXT PRIMARY KEY,payload TEXT NOT NULL)')
        columns={row[1]for row in self.db.execute('PRAGMA table_info(captures)')}
        if 'parser_version'not in columns:self.db.execute('ALTER TABLE captures ADD COLUMN parser_version INTEGER NOT NULL DEFAULT 1')
        self.db.commit();self.observed={};self.done={}
        from collector_commands import DiscardCommands
        self.commands=DiscardCommands(sender)if sender else None

    def scan(self):
        marker=self.folder/'.market-client-context.json'
        if marker.exists() and json.loads(marker.read_text())!={'world':self.world.casefold(),'timezone':self.zone}:
            raise ValueError('A captura automática desta pasta pertence a outro mundo ou fuso. Leitor interrompido.')
        if self.commands:
            self.sender.prepare(self.db);self.commands.process(self.db,self.folder)
        added=0;current={}
        tables={r[0]for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        discarded={r[0]for r in self.db.execute('SELECT hash FROM deliveries WHERE status="discarded"')}if'deliveries'in tables else set()
        for path in sorted(self.folder.iterdir()):
            if path.is_symlink()or not path.is_file()or path.suffix.lower()not in ('.png','.jpg','.jpeg'):continue
            try:
                stat=path.stat();signature=(stat.st_size,stat.st_mtime_ns)
                current[path]=signature
                # Require two consecutive identical scans before reading a newly written image.
                if not stat.st_size or self.observed.get(path)!=signature or self.done.get(path)==signature:continue
                if stat.st_size>30_000_000:continue
                raw=path.read_bytes()
                if path.stat().st_mtime_ns!=stat.st_mtime_ns or len(raw)!=stat.st_size:continue
                digest=hashlib.sha256(raw).hexdigest()
                if digest in discarded:
                    self.done[path]=signature;continue
                if self.db.execute('SELECT 1 FROM captures WHERE hash=? AND parser_version=?',(digest,PARSER_VERSION)).fetchone():
                    self.done[path]=signature;continue
                ensure_space(self.output,Path(tempfile.gettempdir()),minimum=RUNTIME_RESERVE)
                # Read a stable private snapshot; the original may be changed during OCR.
                with tempfile.TemporaryDirectory(prefix='market-frame-')as temp:
                    snapshot=Path(temp)/path.name;snapshot.write_bytes(raw)
                    try:
                        manifest=path.with_suffix('.selection.json');selection=None
                        if manifest.exists():
                            if manifest.is_symlink()or manifest.stat().st_size>16000:raise ValueError('Metadados inválidos.')
                            metadata=json.loads(manifest.read_text())
                            if metadata.get('world')!=self.world.casefold()or metadata.get('source_sha256')!=digest:raise ValueError('Seleção não corresponde à captura e ao mundo.')
                            selection=metadata.get('selection')
                            if not isinstance(selection,dict):raise ValueError('Seleção inválida.')
                        row=read_capture(self.binary,snapshot,self.zone,selection=selection)if selection is not None else read_capture(self.binary,snapshot,self.zone)
                    except (subprocess.SubprocessError,ValueError,OSError):
                        row={'name':None,'buy_offer':None,'sell_offer':None,'status':'needs_review','warnings':['Não foi possível ler esta imagem.'],
                             'source_file':path.name,'source_sha256':digest,'observed_at':None,'timestamp_source':'filename_assumed_timezone'}
                self.db.execute('INSERT INTO captures(hash,payload,parser_version) VALUES(?,?,?) ON CONFLICT(hash) DO UPDATE SET payload=excluded.payload,parser_version=excluded.parser_version',(digest,json.dumps(row,ensure_ascii=False),PARSER_VERSION));self.db.commit()
                self.done[path]=signature
                added+=1
                emit('read',name=row.get('name'),hash=digest,state=row['status'])
                print(f"{row['status']} · {row.get('name')or'Item não identificado'} · {path.name}",flush=True)
            except (OSError,sqlite3.Error)as error:
                if is_full(error):raise
                print(f'Não foi possível processar {path.name}: {type(error).__name__}',file=sys.stderr,flush=True)
        self.observed=current
        if self.sender:
            self.sender.process(self.db)
            cleanup_confirmed(self.db,self.folder)
        self.write_preview()
        return added

    def write_preview(self):
        tables={r[0]for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        query='SELECT payload FROM captures WHERE hash NOT IN (SELECT hash FROM deliveries WHERE status="discarded") ORDER BY rowid DESC LIMIT 200'if'deliveries'in tables else'SELECT payload FROM captures ORDER BY rowid DESC LIMIT 200'
        captures=[json.loads(row[0])for row in self.db.execute(query)]
        data={'format':'tibia-market-capture-preview','version':1,'preview_only':True,'world':self.world,'timezone':self.zone,
              'generated_at':datetime.now(timezone.utc).isoformat(),'captures':captures}
        files={'preview.json':json.dumps(data,ensure_ascii=False,indent=2),'review.json':json.dumps({**data,'captures':[r for r in captures if r['status']not in ('read','no_offers')]},ensure_ascii=False,indent=2),
               'preview.html':render(data,self.sender.summary(self.db)if self.sender else None).replace('<meta charset="utf-8">','<meta charset="utf-8"><meta http-equiv="refresh" content="5">')}
        if self.sender:files['delivery.json']=json.dumps(self.sender.summary(self.db),ensure_ascii=False,indent=2)
        for name,content in files.items():
            temp=self.output/(name+'.tmp');temp.write_text(content);temp.replace(self.output/name)

    def close(self):self.db.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,nargs='?',default=None)
    parser.add_argument('--output',type=Path,default=None)
    parser.add_argument('--world',default='Deslumbra')
    parser.add_argument('--timezone',default='America/Sao_Paulo')
    parser.add_argument('--apply',action='store_true',help='Autoriza envio automático das leituras válidas como Coletor do sistema.')
    parser.add_argument('--once',action='store_true',help='Processa a pasta uma vez e termina.')
    parser.add_argument('--delivery-wait',type=int,default=90,metavar='0..300',help='Tempo de espera por tentativas de envio no modo --once.')
    parser.add_argument('--api',default='https://tibiatracker.onrender.com')
    args=parser.parse_args()
    if not 0<=args.delivery_wait<=300:parser.error('Tempo de espera de envio deve estar entre 0 e 300 segundos.')
    if platform.system()!='Darwin':parser.error('O leitor requer macOS e Apple Vision.')
    if not re.fullmatch('[A-Za-z]{2,40}',args.world):parser.error('Informe um mundo válido.')
    folder,output=paths_for(args.world)
    args.folder=args.folder or folder;args.output=args.output or output
    try:ZoneInfo(args.timezone)
    except (ValueError,ZoneInfoNotFoundError):parser.error('Fuso inválido.')
    try:ensure_space(args.folder,args.output,Path(tempfile.gettempdir()))
    except OSError as error:
        print(MESSAGE if is_full(error)else str(error),file=sys.stderr);return 78 if is_full(error)else 2
    args.folder.mkdir(parents=True,exist_ok=True)
    args.output.mkdir(parents=True,exist_ok=True)
    lock=(args.output/'watch.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close();parser.error('Já existe um leitor usando esta pasta de resultados.')
    runtime=args.output/'reader-runtime.json'
    try:
        runtime.write_text(json.dumps({'pid':os.getpid(),'parser_version':PARSER_VERSION,'discard_commands_version':DISCARD_COMMANDS_VERSION,'automatic_upload':args.apply,'api':args.api,'world':args.world}))
        with tempfile.TemporaryDirectory(prefix='market-reader-')as temp:
            binary=Path(temp)/'recognize'
            emit('phase',key='reading')
            print('Preparando o leitor local…',flush=True)
            subprocess.run(['xcrun','swiftc','-O',str(Path(__file__).with_name('recognize.swift')),'-o',str(binary)],check=True,timeout=180)
            sender=None
            if args.apply:
                from credentials import load_token
                from sender import Sender
                sender=Sender(args.api,load_token(args.api),args.world,args.timezone)
            reader=FolderReader(args.folder,args.output,args.world,args.timezone,binary,sender)
            print(f'Acompanhando: {args.folder}\nPrévia: {args.output/"preview.html"}\nPara encerrar: Ctrl+C',flush=True)
            try:
                if args.once:
                    reader.scan();reader.scan()
                    if sender:
                        deadline=time.monotonic()+args.delivery_wait
                        while True:
                            sender.process(reader.db,limit=25);cleanup_confirmed(reader.db,reader.folder);reader.write_preview()
                            status=sender.summary(reader.db)
                            if not status['pending']or status['disabled']or time.monotonic()>=deadline:break
                            time.sleep(min(2,max(0,deadline-time.monotonic())))
                        if status['pending']and not status['disabled']:
                            sender.message='Envio pendente. Use a opção 6 para continuar tentando ou execute outra rodada.';reader.write_preview();status=sender.summary(reader.db)
                        print(json.dumps(status,ensure_ascii=False))
                        return 2 if status['pending']or status['needs_review']or status['disabled']else 0
                    return 0
                while True:reader.scan();time.sleep(2)
            finally:reader.close()
    except KeyboardInterrupt:
        print('\nLeitor encerrado. Histórico preservado.');return 0
    except (OSError,ValueError,subprocess.SubprocessError)as error:
        print(MESSAGE if is_full(error)else f'Não foi possível iniciar o leitor: {error}',file=sys.stderr);return 78 if is_full(error)else 2
    finally:
        runtime.unlink(missing_ok=True);lock.close()

if __name__=='__main__':raise SystemExit(main())
