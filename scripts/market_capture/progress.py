"""Structured local progress events. Never includes credentials or raw exceptions."""
import json
import os
PREFIX='@tracker '


def emit(kind,**data):
    if os.environ.get('TRACKER_TERMINAL_UI')=='1':print(PREFIX+json.dumps({'event':kind,**data},ensure_ascii=False),flush=True)


def issue_for(reason):
    value=str(reason).casefold()
    if any(t in value for t in ('espaço','space left','storage')):return 'storage'
    if any(t in value for t in ('seleção','localizar','nome exato')):return 'selection'
    if any(t in value for t in ('interromp','janela mudou','foreground','foco','parada solicitada')):return 'interrupted'
    if any(t in value for t in ('credencial','autoriz','401','403')):return 'authorization'
    if any(t in value for t in ('preço','atípico')):return 'price'
    if any(t in value for t in ('api','conexão','timeout')):return 'connection'
    return 'capture'


def guidance_for(error):
    value=(str(error)+' '+str(getattr(error,'stderr',''))).casefold()
    if any(text in value for text in ('gravação de tela','screen capture','screen recording')):return 'Autorize o Terminal em Ajustes do Sistema → Privacidade e Segurança → Gravação de Tela. Depois reabra o atalho.'
    if any(text in value for text in ('acessibilidade','accessibility')):return 'Autorize o Terminal em Ajustes do Sistema → Privacidade e Segurança → Acessibilidade. Depois reabra o atalho.'
    if 'reinicie o leitor contínuo'in value:return 'Encerre o leitor antigo com Ctrl+C e abra novamente a opção 6 para carregar a atualização.'
    issue=issue_for(value)
    return {'storage':'Libere pelo menos 2 GB no disco antes de retomar a coleta.','authorization':'Confira a autorização do coletor. A opção 5 permite configurar o envio.','selection':'O nome do item não foi confirmado. Veja o resumo e use F para repetir as falhas.','interrupted':'Coleta interrompida. Mantenha o Tibia em primeiro plano durante as consultas.','connection':'A conexão não está disponível. Use a opção 11 para sincronizar depois.','price':'A cotação precisa de revisão. Nenhum preço incerto será enviado.'}.get(issue,'A ação não foi concluída. Use D para ver os detalhes e escolha como continuar.')
