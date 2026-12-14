"""Exact item names from Market results, independent of sprite counters."""
from itertools import product
from app.services.market_capture_targets import resolve_item,item_key


def bounds(rows):
    x=min(r['box']['x']for r in rows);y=min(r['box']['y']for r in rows)
    return {'x':x,'y':y,'width':max(r['box']['x']+r['box']['width']for r in rows)-x,'height':max(r['box']['y']+r['box']['height']for r in rows)-y}


def result_items(ocr,left,top,bottom):
    area=[r for r in ocr.get('lines',[])if r['box']['x']<left and top<r['box']['y']<bottom]
    headings=[r for r in area if ''.join(c for c in r.get('text','').casefold()if c.isalpha())=='items'and r.get('confidence',0)>=.8]
    text_left=min(r['box']['x']+r['box']['width']*.7 for r in headings)if headings else 0
    lines=[r for r in area if any(c.isalpha()for c in r.get('text',''))and r['box']['x']>=text_left]
    # Keep alternative OCR readings of the same physical line. Choosing the
    # rightmost reading alone can drop the C from a correct "crawler head".
    bands=[]
    for row in sorted(lines,key=lambda r:r['box']['y']+r['box']['height']/2):
        b=row['box'];center=b['y']+b['height']/2
        band=next((v for v in bands if abs(v['box']['y']+v['box']['height']/2-center)<.006),None)
        if band is None:bands.append({'rows':[row],'box':b})
        else:band['rows'].append(row);band['box']=bounds(band['rows'])
    groups=[]
    for band in sorted(bands,key=lambda r:r['box']['y']):
        if groups:
            def wraps(first,second):
                if min(first.get('confidence',0),second.get('confidence',0))<.8:return False
                a=first['box'];b=second['box'];gap=b['y']-(a['y']+a['height'])
                # Compare actual OCR alternatives, not their inflated union.
                # Adjacent glyph boxes can overlap slightly on wrapped text.
                return -min(a['height'],b['height'])*.35<=gap<=max(a['height'],b['height'],.008)*.8 and abs(a['x']-b['x'])<.004
            if any(wraps(a,b)for a in groups[-1][-1]['rows']for b in band['rows']):
                groups[-1].append(band);continue
        groups.append([band])
    found=[]
    for group in groups:
        alternatives=[]
        for band in group:
            unique={}
            for row in band['rows']:
                if row.get('confidence',0)<.8:continue
                text=' '.join(row['text'].casefold().split())
                if text not in unique or row['confidence']>unique[text]['confidence']:unique[text]=row
            alternatives.append(list(unique.values()))
        if len(group)>3 or any(not rows or len(rows)>8 for rows in alternatives):continue
        candidates={}
        for rows in product(*alternatives):
            name=resolve_item(' '.join(r['text']for r in rows))
            if name:candidates.setdefault(name,rows)
        # Never resolve two contradictory catalog names using the requested
        # search term. A single exact full name must be supported by the image.
        if len(candidates)!=1:continue
        name,rows=next(iter(candidates.items()))
        found.append({'name':name,'box':bounds(rows)})
    return found


def matching_item(items,name,y):
    return [r for r in items if item_key(r['name'])==item_key(name) and r['box']['y']-.008<=y<=r['box']['y']+r['box']['height']+.008]
