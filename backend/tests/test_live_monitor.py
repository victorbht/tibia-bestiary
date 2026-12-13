from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import LiveMonitorPreference
from app.services.account_deletion import request_deletion


def test_layout_is_account_owned_shared_across_characters_and_validated(online):
    path='/online/live-monitor/preferences'
    assert online.get(path).status_code==401
    assert online.get(path,headers=headers()).json()=={'layout':'compact'}
    assert online.patch(path,headers=headers(),json={'layout':'radial'}).json()=={'layout':'radial'}
    assert online.get(path,headers=headers('bob')).json()=={'layout':'compact'}
    assert online.get(path,headers=headers()).json()=={'layout':'radial'}
    assert online.patch(path,headers=headers(),json={'layout':'bad'}).status_code==422
    assert online.patch(path,headers=headers(),json={'layout':'compact','owner_id':'bob-id'}).status_code==422
    assert online.patch(path,headers=headers('bob'),json={'layout':'bestiary'}).status_code==200
    assert online.get(path,headers=headers()).json()=={'layout':'radial'}


def test_account_deletion_removes_layout_preference(online):
    online.patch('/online/live-monitor/preferences',headers=headers(),json={'layout':'radial'})
    with next(app.dependency_overrides[get_session]())as session:
        request_deletion(session,'alice-id','alice@example.test')
        assert session.get(LiveMonitorPreference,'alice-id')is None
