"""Prepare public boss loot facts from explicit TibiaWiki BR fields, offline."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import argparse
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode,quote
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
RARITIES={'lootcomum':'common','lootincomum':'uncommon','lootsemiraro':'semi-rare','lootraro':'rare','lootmuitoraro':'very rare'}
TITLE_ALIASES={"Gaz'haragoth":"Gaz'Haragoth",'Soul Of Dragonking Zyrtarch':'Soul of Dragonking Zyrtarch','The Count of the Core':'The Count Of The Core','The Duke of the Depths':'The Duke Of The Depths','The Scourge Of Oblivion':'The Scourge of Oblivion','Timira The Many-Headed':'Timira the Many-Headed','Urmahlullu The Weakened':'Urmahlullu the Weakened'}
INLINE={'comum':'common','incomum':'uncommon','semi-raro':'semi-rare','semirraro':'semi-rare','raro':'rare','muito raro':'very rare','sempre':'always'}


def parse_loot(text):
    headers=list(re.finditer(r'^\s*\|\s*([A-Za-z_0-9]+)\s*=',text,re.M));items=[];fields=[];unparsed=[]
    for index,header in enumerate(headers):
        field=header[1].lower()
        if field not in {*RARITIES,'loot','lootevent','lootraid'}:continue
        value=text[header.end():headers[index+1].start() if index+1<len(headers) else len(text)]
        # Discard comments and nested annotations; only literal item links are facts.
        value=re.sub(r'<!--.*?-->','',value,flags=re.S);fields.append(field)
        links=list(re.finditer(r'\[\[([^\[\]|]+)(?:\|[^\[\]]*)?\]\]',value));found=0
        for i,link in enumerate(links):
            name=link[1].replace('_',' ').strip()
            if not name or ':' in name or '#' in name or len(name)>200:continue
            tail=value[link.end():links[i+1].start()if i+1<len(links)else len(value)]
            inline=re.match(r"\s*s?\s*\((muito raro|semi-raro|semirraro|incomum|comum|raro|sempre)\)",tail,re.I)
            rarity=INLINE[inline[1].lower()] if inline else RARITIES.get(field)
            items.append({'itemName':name,'rarity':rarity});found+=1
        if value.strip().strip('.').strip() and not found and re.search(r'\{\{|\[\[',value):unparsed.append(field)
    return {'items':items,'fields':fields,'unparsed_fields':unparsed}


def fetch(name,cache):
    path=cache/(hashlib.sha256(name.encode()).hexdigest()+'.json')
    payload=json.loads(path.read_text())if path.exists()else None
    if not payload or 'parse'not in payload:
        url='https://www.tibiawiki.com.br/api.php?'+urlencode({'action':'parse','page':TITLE_ALIASES.get(name,name),'prop':'wikitext|revid','format':'json','redirects':1})
        for attempt in range(3):
            try:
                with urlopen(Request(url,headers={'User-Agent':'TibiaTracker reference maintenance/1.0','Accept':'application/json'}),timeout=20) as response:payload=json.load(response)
                break
            except OSError:
                if attempt==2:raise
                time.sleep(attempt+1)
        path.write_text(json.dumps(payload,ensure_ascii=False))
    page=payload.get('parse')
    if not isinstance(page,dict):raise ValueError(payload.get('error',{}).get('code','Missing page'))
    text=page.get('wikitext',{}).get('*')
    if not isinstance(text,str):raise ValueError('Missing wikitext')
    parsed=parse_loot(text)
    return {'name':name,**parsed,'source':'TibiaWiki BR','source_url':'https://www.tibiawiki.com.br/wiki/'+quote(page['title'].replace(' ','_'),safe=''),
            'source_revision':page.get('revid'),'checked_at':datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=ROOT/'backend/app/data/boss_loot_references.json')
    args=parser.parse_args();args.cache.mkdir(parents=True,exist_ok=True)
    names=[row['name']for row in json.loads((ROOT/'backend/catalog.json').read_text())['bosses']]
    bosses={};errors={}
    with ThreadPoolExecutor(max_workers=4) as executor:
        jobs={executor.submit(fetch,n,args.cache):n for n in names}
        for index,job in enumerate(as_completed(jobs),1):
            name=jobs[job]
            try:bosses[name.casefold()]=job.result()
            except (OSError,ValueError,TypeError,KeyError) as e:errors[name]=str(e)
            if index%25==0:print(f'{index}/{len(names)} · {len(errors)} pendências',flush=True)
    args.output.write_text(json.dumps({'version':1,'bosses':dict(sorted(bosses.items())),'unavailable':errors},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'bosses':len(bosses),'with_items':sum(bool(b['items'])for b in bosses.values()),'unparsed':{b['name']:b['unparsed_fields']for b in bosses.values()if b['unparsed_fields']},'unavailable':errors},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
