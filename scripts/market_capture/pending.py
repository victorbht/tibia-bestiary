"""Operator-confirmed local dismissal, retaining receipts and hash tombstones."""
import fcntl
import json
import sqlite3
from cleanup import cleanup_confirmed
from world_context import paths_for

FINAL=('sent','duplicate','availability_sent','withdrawn','discarded')


def pending_rows(db):
    tables={r[0]for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'captures'not in tables:return []
    rows=db.execute('SELECT c.hash,c.payload,d.status FROM captures c LEFT JOIN deliveries d ON d.hash=c.hash ORDER BY c.rowid DESC').fetchall()if'deliveries'in tables else [(h,p,None)for h,p in db.execute('SELECT hash,payload FROM captures ORDER BY rowid DESC')]
    return [(h,json.loads(p),s)for h,p,s in rows if s not in FINAL]


def discard(db,digests,folder):
    # Call with watch.lock held: a sender must not be racing a cancellation.
    db.execute('CREATE TABLE IF NOT EXISTS deliveries(hash TEXT PRIMARY KEY,status TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,next_retry REAL NOT NULL DEFAULT 0,http_status INTEGER)')
    eligible={h for h,_,_ in pending_rows(db)}
    selected=eligible.intersection(digests)
    with db:
        for digest in selected:
            db.execute('INSERT INTO deliveries(hash,status) VALUES(?,"discarded") ON CONFLICT(hash) DO UPDATE SET status="discarded",next_retry=0',(digest,))
    cleanup_confirmed(db,folder,discarded_only=True)
    return len(selected)


def manage(world):
    folder,output=paths_for(world)
    database=output/'watch.db'
    if not database.exists():print('  Não há leituras pendentes neste mundo.');return 0
    with (output/'watch.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            print('  Encerre o leitor contínuo com Ctrl+C antes de gerenciar as pendências.');return 2
        with sqlite3.connect(database,timeout=5)as db:
            context=db.execute('SELECT value FROM settings').fetchone()
            expected=[str(folder.resolve()),world.casefold(),'America/Sao_Paulo']
            if not context or json.loads(context[0])!=expected:
                raise ValueError('A pasta de leituras não corresponde ao mundo selecionado. Nenhum arquivo alterado.')
            rows=pending_rows(db)
            if not rows:print('  Não há leituras pendentes neste mundo.');return 0
            print('\n  LEITURAS PENDENTES · '+world)
            for index,(_,row,status)in enumerate(rows,1):
                reason='Sem ofertas visíveis'if row.get('status')=='no_offers'else'Aguardando envio'if row.get('status')=='read'and status in (None,'retry')else'Precisa de revisão'
                print(f"  {index:>3}  {row.get('name')or'Item não identificado'} · {reason}")
            print('\n  Número: descartar uma leitura · T: descartar todas · Enter: voltar',flush=True)
            answer=input().strip().casefold()
            if not answer:return 0
            if answer=='t':chosen=rows
            elif answer.isdigit()and 1<=int(answer)<=len(rows):chosen=[rows[int(answer)-1]]
            else:print('  Opção inválida. Nenhuma leitura alterada.');return 2
            print(f'  Descartar {len(chosen)} leitura(s) local(is) e suas capturas? Cotações já enviadas serão preservadas. [s/N]',flush=True)
            if input().strip().casefold()!='s':print('  Nenhuma leitura alterada.');return 0
            count=discard(db,[h for h,_,_ in chosen],folder)
            # Refresh the local preview immediately, without OCR, credentials or network.
            from watch import FolderReader
            reader=FolderReader(folder,output,world,'America/Sao_Paulo',None)
            try:
                tables={r[0]for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if 'upload_context'in tables:
                    from sender import Sender
                    context=db.execute('SELECT api FROM upload_context').fetchone()
                    if context:
                        reader.sender=Sender(context[0],'',world,'America/Sao_Paulo')
                        reader.sender.message='Resumo local. A opção 11 retoma os envios pendentes.'
                reader.write_preview()
            finally:reader.close()
            print(f'  ✓ {count} leitura(s) descartada(s). Não serão enviadas nem relidas.')
    return 0
