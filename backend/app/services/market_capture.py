"""Conservative parsing of OCR boxes from the English Tibia Market window."""
from __future__ import annotations
import re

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
    for side,start,stop,choose in [('sell_offer',sell,buy,min),('buy_offer',buy,end,max)]:
        candidates=[h for h in headers if start['box']['y']<h['box']['y']<stop['box']['y']]
        if len(candidates)!=1:
            result['warnings'].append(f'{side}: coluna Piece Price não reconhecida sem ambiguidade.')
            continue
        header=candidates[0]['box']
        left=header['x']-header['width']*.5
        right=header['x']+header['width']*1.25
        numeric=[];uncertain=0;uncertain_y=[]
        for line in lines:
            b=line['box'];center=b['x']+b['width']/2
            if not (header['y']+header['height']<=b['y']+b['height']/2<stop['box']['y']-header['height'] and left<=center<=right):
                continue
            value=integer(line.get('text',''))
            if value is None or line.get('confidence',0)<.8:
                uncertain+=1;uncertain_y.append(b["y"]+b["height"]/2)
                continue
            numeric.append((value,line))
        numeric.sort(key=lambda pair:pair[1]['box']['y'])
        first_y=numeric[0][1]['box']['y']+numeric[0][1]['box']['height']/2 if numeric else float('inf')
        uncertain_first=bool(uncertain_y) and min(uncertain_y)<first_y
        if first_y>header['y']+header['height']*2 or uncertain_first:
            result['warnings'].append(f'{side}: primeira linha de preço não foi reconhecida; revisão necessária.')
            continue
        value,line=choose(numeric,key=lambda pair:pair[0])
        result[side]=value
        result['evidence'][side]={'text':line['text'],'ocr_score':line['confidence'],'box':line['box'],
                                  'visible_rows_read':len(numeric),'uncertain_rows':uncertain}
        if uncertain:
            result['warnings'].append(f'{side}: {uncertain} linha(s) visível(is) não puderam ser lidas com segurança.')
    if result['buy_offer']is not None and result['sell_offer']is not None and result['buy_offer']>result['sell_offer']:
        result['warnings'].append('Ofertas cruzadas: confira as colunas e a leitura.')
    elif result['name'] and result['buy_offer']is not None and result['sell_offer']is not None:
        result['status']='read' if not result['warnings'] else 'needs_review'
    result['warnings'].append('Confira ordenação e rolagem: o resultado considera somente as ofertas visíveis na captura.')
    return result
