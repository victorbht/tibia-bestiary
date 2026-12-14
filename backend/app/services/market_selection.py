"""Exact item names from the Market results list, including wrapped labels."""
from app.services.market_capture_targets import resolve_item,item_key


def result_items(ocr,left,top,bottom):
    lines=[r for r in ocr.get('lines',[])if any(c.isalpha()for c in r.get('text',''))and r['box']['x']<left and top<r['box']['y']<bottom]
    # Several local OCR passes may report the same physical text line.
    bands=[]
    for row in sorted(lines,key=lambda r:r['box']['y']+r['box']['height']/2):
        b=row['box'];center=b['y']+b['height']/2
        band=next((v for v in bands if abs(v['box']['y']+v['box']['height']/2-center)<.006),None)
        if band is None:bands.append(row)
        elif (row.get('confidence',0),b['x'])>(band.get('confidence',0),band['box']['x']):bands[bands.index(band)]=row
    groups=[]
    for row in sorted(bands,key=lambda r:r['box']['y']):
        if groups:
            previous=groups[-1][-1];a=previous['box'];b=row['box']
            gap=b['y']-(a['y']+a['height'])
            if -.003<=gap<=max(a['height'],b['height'],.008)*.8 and abs(a['x']-b['x'])<.015:
                groups[-1].append(row);continue
        groups.append([row])
    found=[]
    for group in groups:
        name=resolve_item(' '.join(r['text']for r in group))
        if not name or min(r.get('confidence',0)for r in group)<.8:continue
        x=min(r['box']['x']for r in group);y=min(r['box']['y']for r in group)
        found.append({'name':name,'box':{'x':x,'y':y,'width':max(r['box']['x']+r['box']['width']for r in group)-x,'height':max(r['box']['y']+r['box']['height']for r in group)-y}})
    return found


def matching_item(items,name,y):
    return [r for r in items if item_key(r['name'])==item_key(name) and r['box']['y']-.008<=y<=r['box']['y']+r['box']['height']+.008]
