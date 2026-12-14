import json
import sys
from pathlib import Path
import subprocess
import pytest

HERE=Path(__file__).resolve().parents[2]/'scripts/market_capture';sys.path.insert(0,str(HERE))
import launcher
from world_context import select_world,paths_for
import delivery_runner


def test_selection_accepts_only_listed_worlds_and_preserves_explicit_default(capsys):
    answers=iter(['Inventedworld','99','2'])
    assert select_world(['Deslumbra','Antica'],'Deslumbra',lambda _:next(answers))=='Deslumbra'
    assert select_world(['Antica','Deslumbra'],'Deslumbra',lambda _:'antica')=='Antica'
    assert select_world(['Antica','Deslumbra'],'Deslumbra',lambda _:'')=='Deslumbra'
    with pytest.raises(ValueError):select_world([],ask=lambda _:'')


def test_world_paths_are_isolated_and_preserve_legacy_history(tmp_path):
    legacy=paths_for('Deslumbra',tmp_path)
    assert legacy==(tmp_path/'capturas-market',tmp_path/'market-preview-auto')
    other=paths_for('Antica',tmp_path)
    assert other==paths_for('ANTICA',tmp_path)
    assert not set(legacy)&set(other)
    with pytest.raises(ValueError):paths_for('../Antica',tmp_path)


def test_launcher_uses_live_authorized_list_and_passes_world_to_round(tmp_path,monkeypatch):
    config=tmp_path/'config.json';config.write_text(json.dumps({'api':'https://example.test','automatic_upload':True,'world':'Deslumbra'}))
    monkeypatch.setattr(launcher,'CONFIG',config)
    monkeypatch.setattr(launcher,'load_token',lambda api:'test-only')
    monkeypatch.setattr(launcher,'request_json',lambda *a:{'worlds':['Antica','Deslumbra']})
    monkeypatch.setattr(launcher,'select_world',lambda names,previous:'Antica'if names==['Antica','Deslumbra']else pytest.fail())
    saved=[];monkeypatch.setattr(launcher,'save_settings',lambda data:saved.append(data))
    monkeypatch.setattr('builtins.input',lambda _:'9')
    commands=[]
    monkeypatch.setattr(launcher.subprocess,'run',lambda cmd:commands.append(cmd)or subprocess.CompletedProcess(cmd,0))
    assert launcher.run_action('9')==0
    cmd=commands[0]
    assert cmd[cmd.index('--world')+1]=='Antica'
    assert cmd[cmd.index('--group')+1]=='all'
    assert saved[0]['world']=='Antica'
    assert 'test-only'not in ' '.join(cmd)


def test_delivery_uses_same_selected_world_for_folder_and_upload(monkeypatch):
    commands=[]
    monkeypatch.setattr(delivery_runner,'active_reader',lambda *a:False)
    monkeypatch.setattr(delivery_runner.subprocess,'run',lambda cmd:commands.append(cmd)or subprocess.CompletedProcess(cmd,0))
    assert delivery_runner.deliver('https://example.test','Antica')==0
    folder,output=paths_for('Antica');cmd=commands[0]
    assert str(folder)in cmd and cmd[cmd.index('--output')+1]==str(output)
    assert cmd[cmd.index('--world')+1]=='Antica'
