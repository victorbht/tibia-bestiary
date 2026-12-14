"""One-time collector setup. The token is entered privately and saved to macOS Keychain."""
import argparse
import getpass
import json
import subprocess
import sys
from credentials import CONFIG,DEFAULT_API,origin,store_token
from sender import request_json,APIError
from world_context import allowed_world,save_settings


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--api',default=DEFAULT_API);parser.add_argument('--world');args=parser.parse_args()
    try:
        api=origin(args.api)
        print('No tracker: Administração → Coletores de mercado → Criar credencial. Copie a chave e cole abaixo. Ela não aparecerá na tela.')
        token=getpass.getpass('Credencial do coletor: ',stream=sys.stdout).strip()
        if not token.startswith('mkt_')or '\n'in token or '\r'in token:raise ValueError('Credencial inválida.')
        info=request_json(api,'/market/collector',token)
        if info.get('timestamp_precision_seconds')!=600:raise ValueError('O servidor ainda não confirmou a política de horários aproximados.')
        previous=json.loads(CONFIG.read_text()).get('world')if CONFIG.exists()else'Deslumbra'
        world=allowed_world(info,args.world)if args.world else allowed_world(info,previous or '')or next(iter(info.get('worlds',[])),None)
        if not world:raise ValueError('A credencial não permite este mundo.')
        store_token(api,token)
        save_settings({'api':api,'world':world,'automatic_upload':True},path=CONFIG)
        print('Envio automático configurado. Escolha o mundo no atalho antes de cada rodada; a mesma chave será usada nos mundos autorizados.');return 0
    except (ValueError,OSError,APIError,subprocess.SubprocessError)as error:print(str(error),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
