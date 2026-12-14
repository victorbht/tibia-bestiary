"""Conservative parsing of OCR boxes from the English Tibia Market window."""
from __future__ import annotations
import re

PARSER_VERSION=2

ASSETS = {'tibia coin':'Tibia Coin','tibia coins':'Tibia Coin','gold token':'Gold Token','silver token':'Silver Token'}


def key(text):
    return re.sub(r'[^a-z]', '', text.lower())


def integer(text):
    text=text.strip()
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+)',text):
        return None
    value=int(text.replace(',','').replace('.',''))
    return value if 0<value<=1_000_000_000_000 else None


def parse_capture(ocr):
    lines=ocr.get('lines',[])
    def find(label):
        rows=[line for line in lines if key(line.get('text',''))==label and line.get('confidence',0)>=.8]
        return sorted(rows,key=lambda line:line['box']['y'])
    result={'name':None,'buy_offer':None,'sell_offer':None,'status':'needs_review','warnings':[],
            'evidence':{},'requires_confirmation':True,'scope':'visible_offers_only'}
    sells,buys,ends=find('selloffers'),find('buyoffers'),find('createoffer')
    if len(sells)!=1 or len(buys)!=1 or len(ends)!=1:
        result['warnings'].append('Cabeçalhos Sell Offers, Buy Offers e Create Offer não reconhecidos sem ambiguidade.')
        return result
    sell,buy,end=sells[0],buys[0],ends[0]
    if not sell['box']['y']<buy['box']['y']<end['box']['y']:
        result['warnings'].append('Ordem dos blocos de ofertas não reconhecida.')
        return result
    names={ASSETS[line['text'].strip().lower()] for line in lines
           if line.get('confidence',0)>=.8 and line.get('text','').strip().lower() in ASSETS
           and line['box']['x']<sell['box']['x']
           and buy['box']['y']<line['box']['y']<end['box']['y']}
    if len(names)==1:
        result['name']=next(iter(names))
    else:
        result['warnings'].append('Item selecionado não reconhecido: o texto do campo de busca não substitui a seleção.')
    headers=find('pieceprice')
    for side,start,stop in [('sell_offer',sell,buy),('buy_offer',buy,end)]:
        candidates=[h for h in headers if start['box']['y']<h['box']['y']<stop['box']['y']]
        if len(candidates)!=1:
            result['warnings'].append(f'{side}: coluna Piece Price não reconhecida sem ambiguidade.')
            continue
        header=candidates[0]['box']
        left=header['x']-header['width']*.5
        right=header['x']+header['width']*1.25
        # Select the physical first row before interpreting its number. Lower rows
        # cannot supply a fallback price or invalidate a correctly read first row.
        first_row=[]
        for line in lines:
            b=line['box'];center_x=b['x']+b['width']/2;center_y=b['y']+b['height']/2
            if header['y']+header['height']<=center_y<=min(header['y']+header['height']*2,stop['box']['y']-header['height']) and left<=center_x<=right:
                first_row.append(line)
        values=[(integer(line.get('text','')),line)for line in first_row]
        if not values or any(value is None or line.get('confidence',0)<.8 for value,line in values):
            result['warnings'].append(f'{side}: primeira linha de preço não foi reconhecida com segurança; revisão necessária.')
            continue
        if len({value for value,line in values})!=1:
            result['warnings'].append(f'{side}: leituras divergentes na primeira linha; revisão necessária.')
            continue
        value,line=max(values,key=lambda pair:pair[1]['confidence'])
        result[side]=value
        result['evidence'][side]={'text':line['text'],'ocr_score':line['confidence'],'box':line['box'],
                                  'visible_rows_read':1,'uncertain_rows':0}
    if result['buy_offer']is not None and result['sell_offer']is not None and result['buy_offer']>result['sell_offer']:
        result['warnings'].append('Ofertas cruzadas: confira as colunas e a leitura.')
    elif result['name'] and result['buy_offer']is not None and result['sell_offer']is not None:
        result['status']='read' if not result['warnings'] else 'needs_review'
    result['warnings'].append('Primeira linha de cada lado: confira venda em ordem crescente, compra em ordem decrescente e listas no início.')
    return result
