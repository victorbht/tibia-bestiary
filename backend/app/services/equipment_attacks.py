"""Read only explicitly confirmed creature attack types."""
import re
ELEMENTS=('physical','earth','fire','death','energy','holy','ice')
def attack_elements(raw):
    if not isinstance(raw,str): return []
    # Only explicit confirmed numeric fields in Max Damage are usable.
    match=re.search(r'\{\{\s*Max Damage\s*\|([^{}]*)\}\}',raw,re.I)
    if not match: return []
    found=[]
    for key,value in re.findall(r'([a-zA-Z ]+)\s*=\s*([^|]+)',match.group(1)):
        key=key.strip().lower(); value=value.strip()
        if key in ELEMENTS and re.fullmatch(r'\d+(?:\.\d+)?',value) and float(value)>0: found.append(key)
    return sorted(set(found))

