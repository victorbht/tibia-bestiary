"""Apply admin discard requests only to this machine's matching private run."""
import hashlib
import json
import time
from urllib.parse import urlencode
from sender import APIError
from run_reports import recent_jobs,save_job
from pending import discard
from cleanup import cleanup_confirmed


DISCARD_COMMANDS_VERSION=1


class DiscardCommands:
    def __init__(self,sender,clock=time.monotonic):
        self.sender=sender;self.clock=clock;self.next_poll=0

    def process(self,db,folder):
        if self.clock()<self.next_poll or self.sender.disabled:return
        self.next_poll=self.clock()+10
        db.execute('CREATE TABLE IF NOT EXISTS discard_commands(id INTEGER PRIMARY KEY,status TEXT NOT NULL)');db.commit()
        try:
            result=self.sender.transport(self.sender.api,'/market/collector/discards?'+urlencode({'world':self.sender.world}),self.sender.token)
            commands=result.get('commands',[])
            if not isinstance(commands,list):return
            for command in commands[:100]:
                if not isinstance(command,dict):continue
                if type(command.get('id'))is not int or not isinstance(command.get('run_key'),str)or not isinstance(command.get('name'),str):continue
                receipt=db.execute('SELECT status FROM discard_commands WHERE id=?',(command['id'],)).fetchone()
                status=receipt[0]if receipt else self.apply(db,folder,command)
                if status is None:continue  # Another machine or a run not yet durably saved.
                with db:db.execute('INSERT OR IGNORE INTO discard_commands VALUES(?,?)',(command['id'],status))
                self.sender.transport(self.sender.api,'/market/collector/discards',self.sender.token,{'world':self.sender.world,'id':command['id'],'status':status})
        except (APIError,OSError,ValueError):
            # Durable receipts are retried. Network failure must not stop local reading.
            return

    def apply(self,db,folder,command):
        job=next((r for r in recent_jobs(self.sender.world)if r['run_key']==command['run_key']),None)
        if not job:return None
        item=next((i for i in job['items']if i['name']==command['name']),None)
        if not item:return None
        digest=item.get('capture_hash')
        receipt=db.execute('SELECT status FROM deliveries WHERE hash=?',(digest,)).fetchone()if digest else None
        if item['state']in ('sent','duplicate')or receipt and receipt[0]in ('sent','duplicate','availability_sent','withdrawn'):return 'already_sent'
        if item['state']=='pending':return None
        status='not_found'
        if digest:
            if not discard(db,[digest],folder):
                # A captured image can be cancelled before its first OCR scan.
                with db:db.execute('INSERT INTO deliveries(hash,status) VALUES(?,"discarded") ON CONFLICT(hash) DO UPDATE SET status="discarded",next_retry=0',(digest,))
                for manifest in folder.glob('*.selection.json'):
                    if manifest.is_symlink()or manifest.stat().st_size>16000:continue
                    data=json.loads(manifest.read_text())
                    if data.get('source_sha256')!=digest:continue
                    image=manifest.with_suffix('').with_suffix('.png')
                    if image.is_symlink()or not image.is_file()or image.stat().st_size>30_000_000:continue
                    if hashlib.sha256(image.read_bytes()).hexdigest()!=digest:continue
                    image.unlink();manifest.unlink()
            cleanup_confirmed(db,folder,discarded_only=True)
            status='applied'
        item.update(state='discarded',issue=None);job['sequence']+=1;save_job(job)
        return status
