"""Read PNG captures with macOS Vision and generate a local, non-importing preview."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend'))
from app.services.market_capture import parse_capture,PARSER_VERSION


def capture_time(path,zone):
    match=re.search(r'(\d{4}-\d{2}-\d{2}).*?(\d{2})\.(\d{2})\.(\d{2})',path.name)
    if not match:return None
    try:return datetime.fromisoformat(f'{match[1]}T{match[2]}:{match[3]}:{match[4]}').replace(tzinfo=ZoneInfo(zone)).isoformat()
    except ValueError:return None


def render(data,delivery=None):
    esc=html.escape
    fmt=lambda n:'—'if n is None else f'{n:,}'.replace(',','.')
    status=''
    if delivery:
        status=f"<aside class='notice'><strong>Envio automático</strong><p>{esc(delivery['message'])}</p><p>Enviadas: {delivery['sent']} · Já registradas: {delivery['duplicates']} · Pendentes: {delivery['pending']} · Liquidez enviada: {delivery.get('availability_sent',0)} · Sem ofertas: {delivery.get('no_offers',0)} · Revisão: {delivery['needs_review']}</p></aside>"
    rows=''.join(f'''<article><h2>{esc(row['name']or'Item não identificado')}</h2><div class="prices"><section><small>Compra · gp/un.</small><strong>{fmt(row['buy_offer'])}</strong></section><section><small>Venda · gp/un.</small><strong>{fmt(row['sell_offer'])}</strong></section></div><p>{esc(row['observed_at']or'Horário não identificado')}</p><small>{esc(row['source_file'])}</small><p>{esc(' · '.join(row['warnings']))}</p></article>'''for row in data['captures'])
    return f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Prévia de capturas do Market</title><style>body{{font:15px system-ui;background:#edf2ef;color:#192d25;max-width:1050px;margin:auto;padding:24px}}header{{margin-bottom:24px}}h1{{margin-bottom:8px}}main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}article{{background:white;border:1px solid #cedcd3;border-radius:16px;padding:20px;min-width:0}}h2{{font-size:20px}}.prices{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}section{{display:grid;gap:8px}}strong{{font-size:26px;color:#226b51}}small,p{{color:#52685c;line-height:1.5;overflow-wrap:anywhere}}.notice{{padding:16px;border-radius:12px;background:#fff0ca}}</style><header><h1>Market · {esc(data['world'])}</h1><p>{esc('Prévia local. Consulte o resultado de envio abaixo.'if delivery else'Prévia extraída das capturas. Nenhuma cotação foi registrada.')}</p><p class="notice">Confira item, mundo, horário e preços. A leitura usa a primeira linha de cada lado. Confira venda em ordem crescente, compra em ordem decrescente e listas no início. O horário foi inferido do nome do arquivo usando {esc(data['timezone'])}; não é o vencimento da oferta.</p></header>{status}<main>{rows}</main></html>'''


def read_capture(binary,path,zone,selection=None):
    process=subprocess.run([str(binary),str(path)],capture_output=True,text=True,check=True,timeout=60)
    row=parse_capture(json.loads(process.stdout),selection=selection)
    row.update(source_file=path.name,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
               observed_at=capture_time(path,zone),timestamp_source='filename_assumed_timezone')
    if row['observed_at']is None:
        row['status']='needs_review';row['warnings'].append('Confirme o horário da captura; não foi encontrado no nome do arquivo.')
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images',nargs='+',type=Path)
    parser.add_argument('--world',required=True)
    parser.add_argument('--timezone',default='America/Sao_Paulo')
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    if platform.system()!='Darwin':parser.error('A leitura usa Apple Vision e requer macOS.')
    if not re.fullmatch('[A-Za-z]{2,40}',args.world):parser.error('Informe um mundo válido.')
    try:ZoneInfo(args.timezone)
    except Exception:parser.error('Fuso horário inválido.')
    if any(not path.is_file() or path.suffix.lower()not in ('.png','.jpg','.jpeg')for path in args.images):parser.error('Informe arquivos PNG ou JPEG existentes.')
    captures=[]
    with tempfile.TemporaryDirectory(prefix='tibia-market-ocr-')as temp:
        binary=Path(temp)/'recognize'
        subprocess.run(['xcrun','swiftc','-O',str(Path(__file__).with_name('recognize.swift')),'-o',str(binary)],check=True,timeout=180)
        for path in args.images:
            captures.append(read_capture(binary,path,args.timezone))
    data={'format':'tibia-market-capture-preview','version':1,'preview_only':True,'world':args.world,
          'timezone':args.timezone,'generated_at':datetime.now(timezone.utc).isoformat(),'captures':captures}
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'preview.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    (args.output/'preview.html').write_text(render(data))
    print(json.dumps({'preview':str(args.output/'preview.html'),'json':str(args.output/'preview.json'),
                     'items':len(captures),'read':sum(row['status']=='read'for row in captures)},ensure_ascii=False))

if __name__=='__main__':main()
