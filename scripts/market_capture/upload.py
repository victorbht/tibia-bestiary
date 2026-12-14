"""Send a capture preview to the tracker API, without using the web interface."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('preview',type=Path)
    parser.add_argument('--character-id',type=int,help='Modo legado: contribuição pessoal de um personagem.')
    parser.add_argument('--api',default='https://tibiatracker.onrender.com')
    parser.add_argument('--apply',action='store_true',help='Confirma mundo, item, horário e preços e grava o lote.')
    parser.add_argument('--confirm-unusual',action='store_true',help='Confirma diferenças extremas já verificadas pelo operador.')
    args=parser.parse_args()
    target=urlsplit(args.api)
    if target.username or target.password or target.query or target.fragment or target.path not in ('','/'):
        parser.error('Informe somente a origem da API, sem credenciais, caminho ou parâmetros.')
    if not target.hostname or target.scheme!='https' and not (target.scheme=='http'and target.hostname in ('localhost','127.0.0.1','::1')):
        parser.error('Use HTTPS; HTTP é aceito somente em testes locais.')
    if args.character_id is not None and args.character_id<1:parser.error('Informe o ID do personagem de destino.')
    token_env='BESTIARY_ACCESS_TOKEN'if args.character_id else'BESTIARY_COLLECTOR_TOKEN'
    token=os.environ.get(token_env,'').strip()
    if not args.character_id and not token:
        sys.path.insert(0,str(Path(__file__).parent))
        from credentials import load_token
        try:token=load_token(args.api)
        except (ValueError,OSError):parser.error('Configure a credencial pela opção 5 do atalho.')
    if not token:parser.error(f'Defina {token_env} no ambiente. Não use service_role ou credenciais do jogo.')
    if '\n'in token or '\r'in token:parser.error('Token de acesso inválido.')
    try:
        if args.preview.stat().st_size>1_000_000:parser.error('Prévia excede 1 MB.')
        preview=json.loads(args.preview.read_text())
    except (OSError,ValueError):parser.error('Não foi possível ler o JSON da prévia.')
    body={'preview':preview,'confirmed':args.apply,'confirm_unusual':args.confirm_unusual}
    suffix=''if args.apply else'/check'
    prefix=f'/characters/{args.character_id}'if args.character_id else''
    url=f'{args.api.rstrip("/")}{prefix}/market/captures{suffix}'
    request=Request(url,data=json.dumps(body).encode(),method='POST',headers={
        'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'TibiaTracker-Capture/1.0'})
    try:
        with build_opener(NoRedirect()).open(request,timeout=30)as response:
            raw=response.read(1_000_001)
            if len(raw)>1_000_000:raise ValueError('Resposta excede o limite.')
            data=json.loads(raw)
        print(json.dumps(data,ensure_ascii=False,indent=2))
    except HTTPError as error:
        if error.code in (301,302,303,307,308):
            print('A API tentou redirecionar. O token não foi reenviado.',file=sys.stderr)
        elif error.code==401:
            print('Credencial expirada, revogada ou inválida. Renove a credencial correspondente e tente novamente.',file=sys.stderr)
        else:
            try:detail=json.loads(error.read(100_000)).get('detail','Falha na API.')
            except (ValueError,AttributeError):detail='Falha na API.'
            print(json.dumps({'status':error.code,'detail':detail},ensure_ascii=False),file=sys.stderr)
        return 2
    except (URLError,TimeoutError,ValueError,OSError):
        print('Não foi possível concluir a chamada. Consulte novamente ou reenvie o mesmo lote: capturas gravadas não serão duplicadas.',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':raise SystemExit(main())
