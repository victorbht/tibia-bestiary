"""World selection and isolated local storage; no credential or game interaction."""
import json
import os
from pathlib import Path
import re
import tempfile
from credentials import CONFIG


def paths_for(world,desktop=None):
    if not isinstance(world,str)or not re.fullmatch('[A-Za-z]{2,40}',world):raise ValueError('Mundo inválido.')
    desktop=desktop or Path.home()/'Desktop'
    # Preserve the existing Deslumbra history and pending deliveries in place.
    if world.casefold()=='deslumbra':return desktop/'capturas-market',desktop/'market-preview-auto'
    return desktop/'capturas-market-worlds'/world.casefold(),desktop/'market-preview-worlds'/world.casefold()


def allowed_world(info,world):
    names=info.get('worlds',[])
    return next((w for w in names if isinstance(w,str)and w.casefold()==world.casefold()),None)


def save_settings(settings,path=None):
    destination=Path(path or CONFIG)
    destination.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(dir=destination.parent,delete=False)as output:
        temporary=Path(output.name);output.write(json.dumps(settings).encode())
    os.chmod(temporary,0o600);temporary.replace(destination)


def select_world(names,previous=None,ask=input):
    names=sorted({w for w in names if isinstance(w,str)and re.fullmatch('[A-Za-z]{2,40}',w)})
    if not names:raise ValueError('A credencial não tem mundos disponíveis.')
    default=next((w for w in names if previous and w.casefold()==previous.casefold()),None)
    print('\nSelecione o mundo em que o personagem está logado:')
    entries=[f'{index:>2}) {name}'for index,name in enumerate(names,1)]
    for start in range(0,len(entries),4):print('  '.join(value.ljust(18)for value in entries[start:start+4]))
    while True:
        answer=ask(f'Mundo (número ou nome){" [Enter: "+default+"]"if default else""}: ').strip()
        if not answer and default:return default
        if answer.isdigit()and 1<=int(answer)<=len(names):return names[int(answer)-1]
        match=next((w for w in names if w.casefold()==answer.casefold()),None)
        if match:return match
        print('Escolha um mundo da lista. Para cancelar, use Ctrl+C.')
