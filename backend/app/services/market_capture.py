"""Conservative parsing of OCR boxes from the English Tibia Market window."""
from __future__ import annotations
import re
from app.services.market_capture_targets import resolve_item
from app.services.market_selection import result_items,matching_item

PARSER_VERSION=12



def key(text):
    return re.sub(r'[^a-z]', '', text.lower())


def integer(text):
    text=text.strip()
    if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+)',text):
        return None
    value=int(text.replace(',','').replace('.',''))
    return value if 0<value<=1_000_000_000_000 else None


def first_row_limits(lines,header):
    # Font glyphs have different OCR heights. Use the aligned table headings,
    # rather than the short letters in Piece Price alone, to locate row one.
    h=header;scale=h['height'];short_height=scale;center=h['y']+scale/2;aligned=[]
    for line in lines:
        b=line['box']
        if key(line.get('text','')) not in {'name','amount','totalprice','endsat','totalpriceendsat'} or line.get('confidence',0)<.8:continue
        if .5*h['height']<=b['height']<=1.6*h['height'] and abs(b['y']+b['height']/2-center)<=h['height']*.6:
            scale=max(scale,b['height'])
            short_height=min(short_height,b['height'])
            aligned.append(line)
    top=h['y']+h['height'];bottom=h['y']+scale*2.2
    names=[r['box']['x']for r in aligned if key(r['text'])=='name']
    if names:
        left=h['x']-h['width']*.5;right=h['x']+h['width']*1.25
        anchors=[r['box']['y']+r['box']['height']/2 for r in lines
                 if r.get('confidence',0)>=.8 and names[0]<=r['box']['x']<h['x']+h['width']*5
                 and not left<=r['box']['x']+r['box']['width']/2<=right
                 and top<=r['box']['y']+r['box']['height']/2<=h['y']+short_height*2.5]
        if anchors:bottom=min(anchors)+short_height*.35
    return top,bottom


def parse_capture(ocr,selection=None):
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
    items=result_items(ocr,sell['box']['x'],buy['box']['y'],end['box']['y'])
    headers=find('pieceprice')
    if selection is not None:
        name=resolve_item(selection.get('name'));y=selection.get('y')
        chosen=matching_item(items,name,y)if name and type(y)in (int,float)and 0<=y<=1 else []
        if len(chosen)==1:result['name']=chosen[0]['name']
    else:
        buy_headers=[h for h in headers if buy['box']['y']<h['box']['y']<end['box']['y']]
        if len(items)==1 and len(buy_headers)==1:
            h=buy_headers[0]['box'];b=items[0]['box']
            if h['y']+h['height']<=b['y']+min(b['height']/2,.008)<=h['y']+h['height']*2.4:result['name']=items[0]['name']
    if result['name']is None:result['warnings'].append('Item selecionado não reconhecido: o texto do campo de busca não substitui a seleção.')
    empty=[]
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
        top,bottom=first_row_limits(lines,header)
        first_row=[]
        for line in lines:
            b=line['box'];center_x=b['x']+b['width']/2;center_y=b['y']+b['height']/2
            if top<=center_y<=min(bottom,stop['box']['y']-header['height']) and left<=center_x<=right:
                first_row.append(line)
        if not first_row and side in ocr.get('empty_sides',[]):
            empty.append(side)
            result['warnings'].append('Sem ofertas visíveis de '+('compra'if side=='buy_offer'else'venda')+' nesta captura.')
            continue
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
    if result['name']and empty and all(result[side]is not None or side in empty for side in ('buy_offer','sell_offer')):
        result['status']='no_offers';result['empty_sides']=empty
    if result['buy_offer']is not None and result['sell_offer']is not None and result['buy_offer']>result['sell_offer']:
        result['warnings'].append('Ofertas cruzadas: confira as colunas e a leitura.')
    elif result['name'] and result['buy_offer']is not None and result['sell_offer']is not None:
        result['status']='read' if not result['warnings'] else 'needs_review'
    result['warnings'].append('Primeira linha de cada lado: confira venda em ordem crescente, compra em ordem decrescente e listas no início.')
    return result
