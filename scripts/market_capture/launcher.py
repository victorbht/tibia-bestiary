"""Operator-driven terminal product: guided collection, receipts and optional logs."""
import json
from pathlib import Path
import subprocess
import sys
from credentials import CONFIG,DEFAULT_API,load_token
from sender import request_json,APIError
from world_context import select_world,save_settings,paths_for
import terminal_ui as ui
from terminal_ui import run_screen,busy_call
from run_reports import recent_jobs,flush_reports,REPORTS

HERE=Path(__file__).resolve().parent
MENU="""
  COLETAR
   2  TC · Gold Token · Silver Token
   7  Imbuements · 10 itens
   8  Weekly tasks · 10 itens
   9  Rodada mista · 20 itens
  14  Scrolls Basic / Powerful · Void, Vampirism e Strike

  ACOMPANHAR
  10  Repetir apenas as falhas da última rodada
  11  Sincronizar envios e resumos pendentes
  12  Ver o último resumo deste mundo
  13  Gerenciar / descartar leituras pendentes
   6  Leitor contínuo · Ctrl+C para voltar

  PREPARAR
   1  Calibrar o Market          5  Configurar envio
   3  Ver o plano               4  Diagnóstico
   0  Sair
"""


def run_action(choice):
    try:
        if choice in ('1','5'):
            ui.heading('CONFIGURAÇÃO','Siga as instruções do assistente')
            command=['configure.py']if choice=='5'else['client.py','calibrate']
            result=subprocess.run([sys.executable,str(HERE/command[0]),*command[1:]],stderr=subprocess.PIPE,text=True)
            if result.returncode:
                ui.record_error(RuntimeError(result.stderr or'Assistente não concluído.'))
                print('  Assistente não concluído. A opção D mostra os detalhes.')
            return result.returncode
        settings=json.loads(CONFIG.read_text())if CONFIG.exists()else{}
        world=settings.get('world','Deslumbra');api=settings.get('api',DEFAULT_API)
        if choice!='4':
            if settings.get('automatic_upload')is True and choice not in ('12','13'):
                names=busy_call('Carregando mundos autorizados',lambda:request_json(api,'/market/collector',load_token(api))).get('worlds',[])
            else:names=json.loads((HERE.parents[1]/'backend/app/data/worlds.json').read_text())['names']
            world=select_world(names,world)
            if settings:settings['world']=world;save_settings(settings,path=CONFIG)
        if choice=='13':
            from pending import manage
            return manage(world)
        if choice=='12':
            rows=[r for r in recent_jobs(world)if r.get('reportable',True)]
            if rows:ui.LAST=rows[0];ui.summary(rows[0])
            else:print('  Ainda não há rodadas registradas neste mundo.')
            return 0
        common=['--world',world]
        if choice=='3':
            result=subprocess.run([sys.executable,str(HERE/'client.py'),'plan',*common],capture_output=True,text=True)
            if result.returncode:return 2
            plan=json.loads(result.stdout);ui.heading('PRÉVIA',world)
            for name in plan['items']:print('  · '+name)
            print('\n  Este plano não consulta o jogo nem envia preços.');return 0
        if choice=='4':command=['client.py','diagnose',*common];group='all'
        elif choice=='2':command=['workflow.py',*common,'--limit','3'];group='anchors'
        elif choice in ('6','11'):
            folder,output=paths_for(world)
            command=['watch.py',str(folder),'--output',str(output),*common,'--api',api,'--apply']+(['--once']if choice=='11'else[]);group='all'
        elif choice=='10':
            previous=next((r for r in recent_jobs(world)if r['items']and r.get('reportable',True)),None)
            failed=[r['name']for r in previous['items']if r['state']in ('failed','needs_review')]if previous else[]
            if not failed:print('  Não há falhas para repetir na última rodada deste mundo.');return 0
            REPORTS.mkdir(parents=True,exist_ok=True,mode=0o700)
            target=REPORTS/'retry-targets.json';target.write_text(json.dumps({'items':failed}));target.chmod(0o600)
            command=['workflow.py',*common,'--items',str(target),'--limit',str(len(failed))];group=previous['group']
        else:
            group={'7':'imbuement','8':'weekly_task','9':'all','14':'scrolls'}[choice]
            command=['material_workflow.py',*common,'--group',group,'--limit','20'if choice=='9'else'6'if choice=='14'else'10','--max-minutes','10'if choice=='9'else'5']
        code=run_screen([sys.executable,str(HERE/command[0]),*command[1:]],world,group,api,record=settings.get('automatic_upload')is True and choice not in ('4','6','11'),discover=choice in ('6','11'),mode="read"if choice in ('6','11')else"diagnose"if choice=='4'else"collect")
        if choice=='11':busy_call('Sincronizando o histórico das rodadas',lambda:flush_reports(api,world))
        return code
    except KeyboardInterrupt:print('\n  Ação interrompida. Você pode voltar ao menu.');return 130
    except Exception as error:
        try:ui.record_error(error,locals().get('world','Deslumbra'))
        except OSError:pass
        from progress import guidance_for
        print('\n  '+guidance_for(error));return 2


def main():
    try:
        while True:
            ui.heading('CENTRAL DE COLETA','Market · escolha uma ação para começar')
            print(MENU);choice=input('  Escolha: ').strip()
            if choice=='0':return 0
            if choice not in {str(n)for n in range(1,15)}:
                print('  Escolha uma opção do menu.');continue
            run_action(choice)
            while True:
                answer=input('\n  Enter: menu  ·  D: detalhes  ·  F: repetir falhas  ·  0: sair > ').strip().casefold()
                if answer=='0':return 0
                if answer=='d':ui.show_details();continue
                if answer=='f':run_action('10');continue
                break
    except (KeyboardInterrupt,EOFError):print('\n  Até a próxima coleta.');return 0


if __name__=='__main__':raise SystemExit(main())
