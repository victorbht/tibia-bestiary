"""Catalogue-backed set customization. Base attributes are never user overrides.
References: tibia.com/support/?entryid=224&subtopic=gethelp;
tibiawiki.com.br/wiki/Imbuements. Effects are recorded, not added to base defenses.
"""
PROTECTION_IMBUES = {'Snake Skin':'earth','Dragon Hide':'fire','Lich Shroud':'death','Cloud Fabric':'energy','Demon Presence':'holy','Quara Scale':'ice'}

def customization_options(item):
    slot=item['slot']; category=item.get('category','')
    names=[]
    if slot in ('body','offhand') and item.get('offhand_kind')!='quiver':
        names.extend(n for n,e in PROTECTION_IMBUES.items() if not item.get('protections',{}).get(e))
    if slot in ('body','weapon'): names.append('Vampirism')
    if slot in ('head','weapon'): names.append('Void')
    if slot=='weapon': names.append('Strike')
    if slot=='head': names.extend(['Bash','Chop','Slash','Precision','Punch','Epiphany','Blockade'])
    if category=='Club Weapons': names.append('Bash')
    if category=='Axe Weapons': names.append('Chop')
    if category=='Sword Weapons': names.append('Slash')
    if category=='Fist Fighting Weapons': names.append('Punch')
    if category in ('Bows','Crossbows'): names.append('Precision')
    if category in ('Wands','Rods'): names.append('Epiphany')
    if slot=='offhand' and item.get('offhand_kind')!='quiver': names.append('Blockade')
    if category in ('Sword Weapons','Axe Weapons','Club Weapons'): names.extend(['Electrify','Frost','Reap','Scorch','Venom'])
    if slot=='feet': names.extend(['Swiftness','Vibrancy'])
    classification=item.get('classification')
    return {'max_tier':{1:1,2:2,3:3,4:10}.get(classification,0),
            'imbuement_options':sorted(set(names)) if item.get('imbue_slots') else []}
