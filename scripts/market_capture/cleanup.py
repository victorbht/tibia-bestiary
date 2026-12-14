"""Remove only unchanged local capture files with confirmed server receipts."""
import hashlib
import json
from pathlib import Path


def cleanup_confirmed(db,folder,*,discarded_only=False):
    folder=Path(folder)
    tables={row[0]for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'deliveries'not in tables:return 0
    removed=0
    states=('discarded',)if discarded_only else('sent','duplicate','availability_sent','discarded')
    placeholders=','.join('?'for _ in states)
    for digest,payload in db.execute(f'SELECT c.hash,c.payload FROM captures c JOIN deliveries d ON c.hash=d.hash WHERE d.status IN ({placeholders})',states).fetchall():
        row=json.loads(payload);name=row.get('source_file')
        if not isinstance(name,str)or Path(name).name!=name or '/'in name or '\\'in name:continue
        path=folder/name
        try:
            if path.is_symlink()or not path.is_file():continue
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:continue
            path.unlink();removed+=1
            manifest=path.with_suffix('.selection.json')
            if manifest.is_file()and not manifest.is_symlink()and manifest.stat().st_size<16000:
                metadata=json.loads(manifest.read_text())
                if metadata.get('source_sha256')==digest:manifest.unlink()
        except (OSError,ValueError):continue
    if removed:print(f'Limpeza: {removed} captura(s) confirmada(s) ou descartada(s) removida(s). Histórico de envio preservado.',flush=True)
    return removed
