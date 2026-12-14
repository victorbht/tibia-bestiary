"""One operator-started round: query, capture, read and deliver confirmed-valid quotes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from credentials import CONFIG,load_token,DEFAULT_API
from delivery_runner import active_reader,deliver
from world_context import paths_for,allowed_world
from sender import request_json,APIError
from progress import emit,guidance_for


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--world',default='Deslumbra');parser.add_argument('--limit',type=int,default=3);parser.add_argument('--items',type=Path);parser.add_argument('--report',type=Path);args=parser.parse_args()
    settings=json.loads(CONFIG.read_text())if CONFIG.exists()else{}
    automatic=settings.get('automatic_upload')is True
    api=settings.get('api',DEFAULT_API)
    if automatic:
        try:
            info=request_json(api,'/market/collector',load_token(api))
            if not allowed_world(info,args.world):raise ValueError('Credencial sem acesso a este mundo. Atualize a autorização em Administração → Coletores de mercado.')
            if info.get('timestamp_precision_seconds')!=600:raise ValueError('O servidor não confirmou os horários aproximados.')
            active_reader(api,args.world)
        except (ValueError,OSError,APIError)as error:
            emit('attention',text=guidance_for(error));print(str(error));return 2
    else:print('Envio ainda não configurado: esta rodada somente fará capturas. Use a opção 5 para ativá-lo.',flush=True)
    root=Path(__file__).parent
    command=[sys.executable,str(root/'client.py'),'run','--world',args.world,'--output',str(paths_for(args.world)[0]),'--limit',str(args.limit)]
    if args.items:command+=['--items',str(args.items)]
    if args.report:command+=['--report',str(args.report)]
    result=subprocess.run(command)
    if result.returncode in (78,130):return result.returncode
    if not automatic:return result.returncode
    delivered=deliver(api,args.world)
    return result.returncode or delivered

if __name__=='__main__':raise SystemExit(main())
