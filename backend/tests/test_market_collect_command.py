import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from test_online import online,headers
from test_system_market import credential
from test_market_capture_api import body


def test_folder_command_preserves_review_queue_and_replays_safely(online,monkeypatch,tmp_path,capsys):
    key=credential(online,monkeypatch)
    monkeypatch.setenv('BESTIARY_COLLECTOR_TOKEN',key['token'])
    path=Path(__file__).resolve().parents[2]/'scripts/market_capture/collect.py'
    spec=importlib.util.spec_from_file_location('folder_collect_test',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    folder=tmp_path/'images';folder.mkdir();(folder/'capture.png').write_bytes(b'image fixture')
    output=tmp_path/'output';data=body()['preview'];data['captures'][2]['status']='needs_review'
    def run(command,**kwargs):
        if command[1].endswith('preview.py'):
            output.mkdir(exist_ok=True);(output/'preview.json').write_text(json.dumps(data))
            return subprocess.CompletedProcess(command,0)
        assert command[1].endswith('upload.py')and '--character-id'not in command and '--confirm-unusual'not in command
        payload=json.loads(Path(command[2]).read_text())
        endpoint='/market/captures'if '--apply'in command else'/market/captures/check'
        result=online.post(endpoint,headers={'Authorization':'Bearer '+key['token']},json={'preview':payload,'confirmed':'--apply'in command})
        return subprocess.CompletedProcess(command,0 if result.status_code==200 else 2,stdout=result.text,stderr='')
    monkeypatch.setattr(module.subprocess,'run',run)
    arguments=['collect.py',str(folder),'--world','Deslumbra','--output',str(output)]
    monkeypatch.setattr(sys,'argv',arguments)
    assert module.main()==2  # Review queue remains pending, check never writes.
    assert online.get('/characters/2/market/observations?scope=community',headers=headers('bob')).json()['total']==0
    monkeypatch.setattr(sys,'argv',[*arguments,'--apply'])
    assert module.main()==2
    assert json.loads((output/'result-1.json').read_text())['imported']==2
    assert len(json.loads((output/'review.json').read_text())['captures'])==1
    assert module.main()==2
    assert json.loads((output/'result-1.json').read_text())['duplicates']==2
    assert key['token']not in capsys.readouterr().out
