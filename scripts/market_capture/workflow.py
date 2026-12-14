"""One operator-started round: query, capture, read and deliver confirmed-valid quotes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from credentials import CONFIG,load_token,DEFAULT_API


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--world',default='Deslumbra');parser.add_argument('--limit',type=int,default=3);args=parser.parse_args()
    settings=json.loads(CONFIG.read_text())if CONFIG.exists()else{}
    automatic=settings.get('automatic_upload')is True
    api=settings.get('api',DEFAULT_API)
    if automatic:
        if settings.get('world','').casefold()!=args.world.casefold():print('Configuração de envio pertence a outro mundo. Reconfigure pela opção 5.');return 2
        try:load_token(api)
        except (ValueError,OSError):print('Credencial indisponível. Reconfigure pela opção 5.');return 2
    else:print('Envio ainda não configurado: esta rodada somente fará capturas. Use a opção 5 para ativá-lo.',flush=True)
    root=Path(__file__).parent
    result=subprocess.run([sys.executable,str(root/'client.py'),'run','--world',args.world,'--limit',str(args.limit)])
    if result.returncode:return result.returncode
    if not automatic:return 0
    return subprocess.run([sys.executable,str(root/'watch.py'),'--world',args.world,'--api',api,'--once','--apply']).returncode

if __name__=='__main__':raise SystemExit(main())
