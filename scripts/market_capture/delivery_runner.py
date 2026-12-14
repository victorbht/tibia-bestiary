"""Share the image reader safely between one-shot rounds and a running watcher."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from preview import PARSER_VERSION

DEFAULT_OUTPUT=Path.home()/'Desktop/market-preview-auto'


def active_reader(api,world,output=DEFAULT_OUTPUT):
    if not output.exists():return False
    with (output/'watch.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            file=output/'reader-runtime.json'
            info=json.loads(file.read_text())if file.exists()else{}
            if info.get('parser_version')!=PARSER_VERSION or not info.get('automatic_upload')or info.get('api')!=api or info.get('world','').casefold()!=world.casefold():
                raise ValueError('Reinicie o leitor contínuo: Ctrl+C no Terminal antigo e depois opção 6 no atalho. Ele precisa carregar o catálogo atualizado e o envio automático.')
            return True
    return False


def deliver(api,world):
    if active_reader(api,world):print('O leitor contínuo atualizado cuidará da leitura e do envio destas capturas.',flush=True);return 0
    return subprocess.run([sys.executable,str(Path(__file__).with_name('watch.py')),'--world',world,'--api',api,'--once','--apply']).returncode
