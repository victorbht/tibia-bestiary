"""Interactive collector menu: select an authorized world before each round."""
import json
from pathlib import Path
import subprocess
import sys
from credentials import CONFIG,DEFAULT_API,load_token
from sender import request_json,APIError
from world_context import select_world,save_settings,paths_for

HERE=Path(__file__).resolve().parent
MENU='''\nConsultas do Market · experimental

1) Calibrar os dois pontos
2) Consultar TC, Gold Token e Silver Token
3) Ver o plano sem controlar o jogo
4) Diagnosticar a leitura do Market
5) Configurar envio automático
6) Ler e enviar capturas continuamente
7) Rodar 10 itens de imbuement
8) Rodar 10 itens de weekly tasks
9) Rodar 20 materiais (weekly + imbue)
0) Sair
'''


def run_action(choice):
    try:
        if choice=='5':return subprocess.run([sys.executable,str(HERE/'configure.py')]).returncode
        settings=json.loads(CONFIG.read_text())if CONFIG.exists()else{}
        world=settings.get('world','Deslumbra');api=settings.get('api',DEFAULT_API)
        if choice not in ('1','4'):
            if settings.get('automatic_upload')is True:
                names=request_json(api,'/market/collector',load_token(api)).get('worlds',[])
            else:
                snapshot=HERE.parents[1]/'backend/app/data/worlds.json'
                names=json.loads(snapshot.read_text())['names']
            world=select_world(names,world)
            if settings:
                settings['world']=world;save_settings(settings)
            print(f'\nMundo desta rodada: {world}. Confirme que o personagem está logado nesse mundo.\n',flush=True)
        common=['--world',world]
        if choice in ('1','3','4'):
            command=['client.py',{'1':'calibrate','3':'plan','4':'diagnose'}[choice],*common]
        elif choice=='2':command=['workflow.py',*common,'--limit','3']
        elif choice=='6':
            folder,output=paths_for(world)
            command=['watch.py',str(folder),'--output',str(output),*common,'--api',api,'--apply']
        else:
            command=['material_workflow.py',*common,'--group',{'7':'imbuement','8':'weekly_task','9':'all'}[choice],'--limit','20'if choice=='9'else'10','--max-minutes','10'if choice=='9'else'5']
        return subprocess.run([sys.executable,str(HERE/command[0]),*command[1:]]).returncode
    except KeyboardInterrupt:print('\nCancelado.');return 130
    except (ValueError,OSError,APIError,subprocess.SubprocessError)as error:print(str(error),file=sys.stderr);return 2

def main():
    try:
        while True:
            print(MENU);choice=input('Opção: ').strip()
            if choice=='0':return 0
            if choice not in {str(n)for n in range(1,10)}:
                print('Opção inválida. Escolha uma opção do menu.');continue
            result=run_action(choice)
            print('\nAção concluída.'if result==0 else'\nAção encerrada com pendências. Confira as mensagens acima.')
            if input('Enter para voltar ao menu ou 0 para sair: ').strip()=='0':return 0
    except (KeyboardInterrupt,EOFError):print('\nEncerrado.');return 0


if __name__=='__main__':raise SystemExit(main())
