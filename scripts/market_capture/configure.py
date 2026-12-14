"""One-time collector setup. The token is entered privately and saved to macOS Keychain."""
import argparse
import getpass
import json
import os
import subprocess
from pathlib import Path
import tempfile
from credentials import CONFIG,DEFAULT_API,origin,store_token
from sender import request_json,APIError


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--api',default=DEFAULT_API);parser.add_argument('--world',default='Deslumbra');args=parser.parse_args()
    try:
        api=origin(args.api)
        print('No tracker: Administração → Coletores de mercado → Criar credencial. Copie a chave e cole abaixo. Ela não aparecerá na tela.')
        token=getpass.getpass('Credencial do coletor: ').strip()
        if not token.startswith('mkt_')or '\n'in token or '\r'in token:raise ValueError('Credencial inválida.')
        info=request_json(api,'/market/collector',token)
        if info.get('timestamp_precision_seconds')!=600:raise ValueError('O servidor ainda não confirmou a política de horários aproximados.')
        if args.world.casefold()not in {w.casefold()for w in info.get('worlds',[])}:raise ValueError('A credencial não permite este mundo.')
        store_token(api,token)
        CONFIG.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with tempfile.NamedTemporaryFile(dir=CONFIG.parent,delete=False)as output:
            path=Path(output.name);output.write(json.dumps({'api':api,'world':args.world,'automatic_upload':True}).encode())
        os.chmod(path,0o600);path.replace(CONFIG)
        print('Envio automático configurado. A opção 2 agora consultará os itens e enviará as leituras válidas ao tracker.');return 0
    except (ValueError,OSError,APIError,subprocess.SubprocessError)as error:print(str(error));return 2

if __name__=='__main__':raise SystemExit(main())
