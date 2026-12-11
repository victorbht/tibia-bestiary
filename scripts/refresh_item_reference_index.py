"""Expand the shared item index from the existing public reference.

Fetches verified names/categories for search and snapshots details for creature
products, runes, liquids and tokens. Never reads character hunts or market values.
"""
import concurrent.futures
import json
import math
from pathlib import Path
from datetime import datetime,timezone
from refresh_equipment_catalog import BASE,CACHE,fetch,reference

DEST=Path(__file__).resolve().parents[1]/'backend/app/data/item_references.json'
DETAIL_CATEGORIES={'Creature Products','Runes','Liquids','Game Tokens'}
ANCHORS={'Tibia Coin','Gold Token','Silver Token'}

def main():
    first=fetch(BASE+'?page=1');index=first['items']
    with concurrent.futures.ThreadPoolExecutor(max_workers=5)as pool:
        for page in pool.map(lambda n:fetch(BASE+'?page='+str(n)),range(2,math.ceil(first['totalCount']/first['pageSize'])+1)):index.extend(page['items'])
    if len(index)!=first['totalCount']:raise ValueError('Incomplete reference index')
    if len({r['name'].casefold()for r in index})!=len(index):raise ValueError('Duplicate reference names')
    checked=datetime.now(timezone.utc).isoformat()
    rows={r['name'].casefold():{'name':r['name'],'category':r.get('categoryName'),'primary_type':r.get('primaryType'),'source_url':r.get('wikiUrl'),'source_updated_at':r.get('lastUpdated'),'image_asset_id':(r.get('primaryImage')or{}).get('assetId'),'checked_at':checked}for r in index}
    CACHE.mkdir(exist_ok=True)
    targets=[r['name']for r in index if r.get('categoryName')in DETAIL_CATEGORIES or r['name']in ANCHORS]
    previous={r['name'].casefold():r for r in json.loads(DEST.read_text())['items']}if DEST.exists()else{}
    verified=0;failures=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:
        for i,(name,data)in enumerate(pool.map(reference,targets),1):
            row=rows[name.casefold()]
            if data:
                attrs={a['key']:a.get('value')for a in (data.get('additionalAttributes')or{}).get('entries')or[]if isinstance(a,dict)and'key'in a}
                row['details']={'dropped_by':[n for n in (data.get('droppedBy')or[])if isinstance(n,str)and len(n)<=150],'notes':str(attrs.get('notes')or'')[:600],'checked_at':checked,'source_updated_at':data.get('lastUpdated')};verified+=1
            else:
                old=previous.get(name.casefold(),{})
                if old.get('details'):row['details']=old['details']
                failures.append(name)
            if i%100==0:print(f'Checked details {i}/{len(targets)}',flush=True)
    payload={'checked_at':checked,'source':'TibiaData / TibiaWiki','source_url':BASE,'coverage':'partial','items':sorted(rows.values(),key=lambda r:r['name'].casefold())}
    DEST.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'indexed':len(rows),'details_verified':verified,'unavailable':failures}),flush=True)

if __name__=='__main__':main()
