"""Share the image reader safely between one-shot rounds and a running watcher."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from preview import PARSER_VERSION
from collector_commands import DISCARD_COMMANDS_VERSION
from world_context import paths_for


def active_reader(api,world,output=None):
    output=output or paths_for(world)[1]
    if not output.exists():return False
    with (output/'watch.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            file=output/'reader-runtime.json'
            info=json.loads(file.read_text())if file.exists()else{}
            if info.get('discard_commands_version')!=DISCARD_COMMANDS_VERSION or info.get('parser_version')!=PARSER_VERSION or not info.get('automatic_upload')or info.get('api')!=api or info.get('world','').casefold()!=world.casefold():
                raise ValueError('Reinicie o leitor contínuo: Ctrl+C no Terminal antigo e depois opção 6 no atalho. Ele precisa carregar o catálogo atualizado e o envio automático.')
            return True
    return False


def deliver(api,world):
    if active_reader(api,world):print('O leitor contínuo atualizado cuidará da leitura e do envio destas capturas.',flush=True);return 0
    folder,output=paths_for(world)
    return subprocess.run([sys.executable,str(Path(__file__).with_name('watch.py')),str(folder),'--output',str(output),'--world',world,'--api',api,'--once','--apply']).returncode
