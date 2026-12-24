from datetime import datetime, timezone
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from app.main import app
from app.database import get_session
from app.models import Character, Creature, Boss, GuildMember, HuntImport, BestiaryUpdate, SnapshotImport
from app.services import online_auth


@pytest.fixture
def online(monkeypatch) -> Generator[TestClient, None, None]:
    for key, value in {"BESTIARY_ONLINE": "1", "BESTIARY_MARKET_SHARED": "0", "SUPABASE_URL": "https://auth.example.test",
        "SUPABASE_ANON_KEY": "public-test", "SUPABASE_SERVICE_ROLE_KEY": "private-test",
        "BESTIARY_ADMIN_EMAILS": "admin@example.test"}.items():
        monkeypatch.setenv(key, value)
    identities = {
        "alice": {"id": "alice-id", "email": "alice@example.test", "email_confirmed_at": "2026-01-01"},
        "bob": {"id": "bob-id", "email": "bob@example.test", "email_confirmed_at": "2026-01-01"},
        "outsider": {"id": "outsider", "email": "other@example.test", "email_confirmed_at": "2026-01-01"},
    }
    def provider(method, path, *, token=None, **kwargs):
        from fastapi import HTTPException
        if token not in identities:
            raise HTTPException(401, "Invalid token")
        return identities[token]
    monkeypatch.setattr(online_auth, "provider_request", provider)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    def sessions():
        with Session(engine) as session:
            yield session
    app.dependency_overrides[get_session] = sessions
    with TestClient(app) as client:
        with Session(engine) as session:
            session.add_all([
                GuildMember(email="alice@example.test"), GuildMember(email="bob@example.test"),
                Character(id=1, name="Alice Char", owner_id="alice-id"),
                Character(id=2, name="Bob Char", owner_id="bob-id"),
                Character(id=3, name="Offline Char"),
                Creature(id=1, name="Dragon", kills_required=1000, charm_points=25),
                Boss(id=1, name="Scarlett Etzel"),
            ])
            session.commit()
        yield client
    app.dependency_overrides.clear()


def headers(who="alice"):
    return {"Authorization": "Bearer " + who}


def test_weekly_targets_are_owned_by_the_character_owner(online):
    assert online.get("/characters/1/hunt-planner/weekly").status_code == 401
    assert online.put("/characters/1/hunt-planner/weekly/targets", headers=headers(), json={"creature_ids": [1]}).status_code == 200
    assert online.get("/characters/1/hunt-planner/weekly", headers=headers("bob")).status_code == 404
    assert online.put("/characters/1/hunt-planner/weekly/targets", headers=headers("bob"), json={"creature_ids": []}).status_code == 404
    assert online.get("/characters/1/hunt-planner/weekly", headers=headers()).json()["selected_ids"] == [1]
    assert online.get("/characters/2/hunt-planner/weekly", headers=headers("bob")).json()["selected_ids"] == []


def test_main_character_is_private_persistent_and_unique_per_owner(online):
    second = online.post("/characters", headers=headers(), json={"name": "Second Alice"}).json()
    assert online.post("/characters/2/main", headers=headers("bob")).status_code == 200
    assert online.post("/characters/2/main", headers=headers()).status_code == 404
    assert online.post("/characters/1/main", headers=headers()).json()["is_main"] is True
    assert online.post(f"/characters/{second['id']}/main", headers=headers()).json()["is_main"] is True
    chars = online.get("/characters", headers=headers()).json()
    assert [row["id"] for row in chars if row["is_main"]] == [second["id"]]
    assert online.get("/characters/2", headers=headers("bob")).json()["is_main"] is True
    assert online.delete(f"/characters/{second['id']}", headers=headers()).status_code == 200
    assert online.get("/characters/1", headers=headers()).json()["is_main"] is True


def test_online_authorization_covers_existing_routes(online):
    assert online.get("/characters").status_code == 401
    assert online.get("/characters", headers=headers("outsider")).status_code == 403
    assert [row["id"] for row in online.get("/characters", headers=headers()).json()] == [1]
    for path in ("/characters/2", "/characters/2/bestiary", "/characters/2/bosstiary", "/characters/2/hunt-analyser/imports"):
        assert online.get(path, headers=headers()).status_code == 404
    assert online.delete("/characters/2", headers=headers()).status_code == 404
    assert online.post("/admin/creatures/sync", headers=headers()).status_code == 403
    result = online.post("/characters", headers=headers(), json={"name": "New Alice"})
    assert result.status_code == 200
    assert result.json()["owner_id"] == "alice-id"


def test_visibility_is_enforced_for_profiles_and_comparisons(online):
    assert online.get("/online/profiles/2", headers=headers()).status_code == 404
    assert online.patch("/online/characters/2/visibility", headers=headers(), json={"public": True}).status_code == 404
    assert online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": True}).status_code == 200
    assert online.get("/online/profiles/2", headers=headers()).status_code == 200
    assert online.get("/online/profiles/2/compare?mine=1", headers=headers()).status_code == 403
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public": True})
    assert online.get("/online/profiles/2/compare?mine=1", headers=headers()).status_code == 200
    assert online.get("/online/profiles/1/compare?mine=2", headers=headers()).status_code == 404
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": False})
    assert online.get("/online/profiles/2", headers=headers()).status_code == 404
    assert [row["id"] for row in online.get("/online/characters", headers=headers()).json()] == [1]


def test_progress_history_and_undo_are_scoped_to_the_owner(online):
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 30})
    event = online.get("/characters/1/changes", headers=headers()).json()["items"][0]["id"]
    assert online.get("/characters/1/changes", headers=headers("bob")).status_code == 404
    assert online.post(f"/characters/1/changes/{event}/undo", headers=headers("bob")).status_code == 404
    assert online.get(f"/characters/2/changes/{event}", headers=headers("bob")).status_code == 404
    assert online.post(f"/characters/2/changes/{event}/undo", headers=headers("bob")).status_code == 404
    assert online.get("/characters/1/bestiary", headers=headers()).json()["items"][0]["kills"] == 30
    assert online.get("/characters/1/evolution", headers=headers("bob")).status_code == 404
    assert online.patch("/characters/1/goals", headers=headers("bob"), json={"daily_valid_kills": 100}).status_code == 404
    assert online.get("/characters/1/goals", headers=headers()).json()["daily_valid_kills"] == 0
    assert online.put("/characters/1/hunt-objectives/1", headers=headers()).status_code == 200
    assert online.get("/characters/2/hunt-objectives/ids", headers=headers("bob")).json()["creature_ids"] == []
    assert online.get("/characters/1/hunt-objectives", headers=headers("bob")).status_code == 404
    assert online.delete("/characters/1/hunt-objectives/1", headers=headers("bob")).status_code == 404
    assert online.put("/characters/1/hunt-objectives/1", headers=headers("bob")).status_code == 404
    assert online.get("/characters/1/hunt-objectives/ids", headers=headers()).json()["creature_ids"] == [1]


def test_snapshot_is_owned_baseline_and_uses_server_catalog(online):
    snapshot = {"schema_version": 1, "source": "tibia-bestiary-tracker",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "character": {"id": 2, "name": "Imported Char", "owner_id": "bob-id"},
        "bestiary": {"items": [{"name": "Dragon", "creature_id": 999, "kills": 1200, "echo_warden_completed": True}]},
        "bosstiary": {"items": [{"name": "Scarlett Etzel", "boss_id": 999, "kills": 5}]}}
    preview = online.post("/online/imports/preview", headers=headers(), json=snapshot)
    assert preview.status_code == 200
    assert preview.json()["valid_kills"] == 1000
    assert preview.json()["character"]["name"] == "Imported Char"
    assert preview.json()["summary"]["completed"] == 1
    assert preview.json()["summary"]["charm_points"] == 35
    assert preview.json()["summary"]["echo_wardens"] == 1
    assert len(online.get("/characters", headers=headers()).json()) == 1
    result = online.post("/online/imports/confirm", headers=headers(), json=snapshot)
    assert result.status_code == 200
    character_id = result.json()["character"]["id"]
    assert result.json()["character"]["owner_id"] == "alice-id"
    assert result.json()["character"]["guild_public"] is True
    evolution = online.get(f"/characters/{character_id}/evolution", headers=headers()).json()
    assert evolution["baseline_kind"] == "offline_import"
    assert evolution["baseline"]["charm_points"] == 35
    assert evolution["since_baseline"]["charm_points"] == 0
    assert evolution["summary"]["hunt_valid_kills"] == 0
    assert online.get(f"/characters/{character_id}/hunt-analyser/imports", headers=headers()).json() == []
    assert online.post("/online/imports/confirm", headers=headers(), json=snapshot).status_code == 409
    assert online.get(f"/characters/{character_id}/bestiary", headers=headers("bob")).status_code == 404
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(SnapshotImport)).first() is not None
        assert session.exec(select(HuntImport)).first() is None
        assert session.exec(select(BestiaryUpdate)).first() is None


def test_unknown_snapshot_entries_block_confirm_without_partial_character(online):
    snapshot = {"schema_version": 1, "source": "tibia-bestiary-tracker",
        "exported_at": datetime.now(timezone.utc).isoformat(), "character": {"name": "Unmapped"},
        "bestiary": {"items": [{"name": "Unknown", "kills": 4}]}}
    assert online.post("/online/imports/preview", headers=headers(), json=snapshot).json()["unknown"]
    assert online.post("/online/imports/confirm", headers=headers(), json=snapshot).status_code == 422
    assert len(online.get("/characters", headers=headers()).json()) == 1


def test_suspended_members_cannot_access_public_profiles_or_own_data(online):
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": True})
    with next(app.dependency_overrides[get_session]()) as session:
        member = session.exec(select(GuildMember).where(GuildMember.email == "alice@example.test")).first()
        member.active = False
        session.add(member)
        session.commit()
    assert online.get("/characters", headers=headers()).status_code == 403
    assert online.get("/online/profiles/2", headers=headers()).status_code == 403
    assert online.post("/online/invites", headers=headers("bob"), json={"email": "new@example.test"}).status_code == 403


def test_community_profiles_group_only_visible_characters_without_exposing_identity(online):
    public = online.post("/characters", headers=headers("bob"), json={"name": "Bob Public Alt", "world": "Yubra"}).json()
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": True})
    online.patch(f"/online/characters/{public['id']}/visibility", headers=headers("bob"), json={"public": True})
    private = online.post("/characters", headers=headers("bob"), json={"name": "Secret Bob Main", "guild_public":False}).json()
    online.post(f"/characters/{private['id']}/main", headers=headers("bob"))
    directory = online.get("/online/characters", headers=headers()).json()
    bob = [row for row in directory if not row["owned"]]
    assert len(bob) == 2
    assert len({row["profile_key"] for row in bob}) == 1
    assert bob[0]["profile_key"] != directory[0]["profile_key"]
    assert {row["profile_name"] for row in bob} == {"Bob Char"}
    assert "bob-id" not in str(directory)
    assert "bob@example.test" not in str(directory)
    assert "Secret Bob Main" not in str(directory)
    assert online.get(f"/online/profiles/{private['id']}", headers=headers()).status_code == 404
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": False})
    remaining = [row for row in online.get("/online/characters", headers=headers()).json() if not row["owned"]]
    assert len(remaining) == 1
    assert remaining[0]["profile_key"] == bob[0]["profile_key"]
    assert remaining[0]["profile_name"] == "Bob Public Alt"


def test_boss_objectives_are_private_even_for_public_characters(online):
    path = "/characters/1/boss-objectives"
    assert online.get(path).status_code == 401
    assert online.put(path + "/1", headers=headers()).status_code == 200
    assert online.get(path, headers=headers()).json() == {"boss_ids": [1]}
    assert online.patch("/online/characters/1/visibility", headers=headers(), json={"public": True}).status_code == 200
    for method, url in (("GET", path), ("PUT", path + "/1"), ("DELETE", path + "/1")):
        assert online.request(method, url, headers=headers("bob")).status_code == 404
    assert online.get("/characters/2/boss-objectives", headers=headers("bob")).json() == {"boss_ids": []}
    assert online.get(path, headers=headers()).json() == {"boss_ids": [1]}


def test_personalized_hunts_require_character_ownership(online):
    path='/characters/1/hunt-planner/recommendations'
    assert online.get(path).status_code==401
    assert online.get(path,headers=headers('bob')).status_code==404
    assert online.get(path,headers=headers()).status_code==200
    assert online.get('/characters/999/hunt-planner/recommendations',headers=headers()).status_code==404


def test_paginated_hunt_history_requires_ownership(online):
    path='/characters/1/hunt-analyser/history'
    assert online.get(path).status_code==401
    assert online.get(path,headers=headers('bob')).status_code==404
    assert online.get(path,headers=headers()).status_code==200


def test_spot_associations_are_owned_and_do_not_expose_other_hunts(online):
    path='/characters/1/hunt-analyser/'
    assert online.get(path+'spots',headers=headers('bob')).status_code==404
    assert online.get(path+'spots').status_code==401
    assert online.post(path+'import',headers=headers(),json={'text':'Killed Monsters:\n  5x dragon'}).status_code==200
    assert online.patch('/characters/2/hunt-analyser/imports/1/spot',headers=headers('bob'),json={'spot_slug':None}).status_code==404
    assert online.patch(path+'imports/1/spot',headers=headers(),json={'spot_slug':None}).status_code==200


@pytest.mark.parametrize('payload', [{}, {'confirmation':'excluir','irreversible':True},
    {'confirmation':'EXCLUIR MINHA CONTA','irreversible':False},
    {'confirmation':'EXCLUIR MINHA CONTA','irreversible':1},
    {'confirmation':'EXCLUIR MINHA CONTA','irreversible':True,'owner_id':'bob-id'}])
def test_account_deletion_requires_explicit_confirmation(online, payload):
    assert online.request('DELETE','/online/account',headers=headers(),json=payload).status_code == 422
    assert online.get('/characters/1',headers=headers()).status_code == 200


def test_account_deletion_only_removes_authenticated_owner(online, monkeypatch):
    from app.models import AccountAppearance, AccountDeletion, CommunityChallenge, ChallengeParticipant
    from app.models import BestiaryProgress, WeeklyReminder
    with next(app.dependency_overrides[get_session]()) as session:
        session.add_all([BestiaryProgress(character_id=1,creature_id=1,kills=30),
            BestiaryProgress(character_id=2,creature_id=1,kills=40),
            HuntImport(character_id=1,raw_text='personal hunt',content_hash='alice-hunt'),
            HuntImport(character_id=2,raw_text='other hunt',content_hash='bob-hunt'),
            WeeklyReminder(owner_id='alice-id'),WeeklyReminder(owner_id='bob-id')])
        session.commit()
    online.patch("/online/appearance",headers=headers(),json={"frame_id":"classic","badges_public":True})
    online.patch("/online/appearance",headers=headers("bob"),json={"frame_id":"classic"})
    original = online_auth.provider_request
    calls=[]
    def provider(method,path,**kwargs):
        if method=='DELETE':
            calls.append((path,kwargs)); return {}
        return original(method,path,**kwargs)
    monkeypatch.setattr(online_auth,'provider_request',provider)
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(CommunityChallenge(id=1,owner_id='alice-id',title='Private title',metric='valid_kills',target_kills=100,creatures_json='[]',ends_at=datetime(2027,1,1)))
        session.commit()
        session.add_all([ChallengeParticipant(challenge_id=1,owner_id='alice-id',character_id=1),ChallengeParticipant(challenge_id=1,owner_id='bob-id',character_id=2)])
        session.commit()
    response=online.request('DELETE','/online/account',headers=headers(),json={'confirmation':'EXCLUIR MINHA CONTA','irreversible':True})
    assert response.status_code==200 and response.json()['status']=='deleted'
    assert calls==[('admin/users/alice-id',{'admin':True,'payload':{'should_soft_delete':False},'allow_not_found':True})]
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.get(Character,1) is None
        assert session.get(Character,2) is not None and session.get(Character,3) is not None
        assert session.get(Creature,1) is not None
        assert [row.character_id for row in session.exec(select(HuntImport)).all()]==[2]
        assert [row.character_id for row in session.exec(select(BestiaryProgress)).all()]==[2]
        assert session.get(WeeklyReminder,'alice-id') is None
        assert session.get(WeeklyReminder,'bob-id') is not None
        assert session.get(AccountDeletion,'alice-id') is None
        assert session.get(AccountAppearance,'alice-id') is None
        assert session.get(AccountAppearance,'bob-id').frame_id=='classic'
        assert session.exec(select(GuildMember).where(GuildMember.email=='alice@example.test')).first() is None
        challenge=session.get(CommunityChallenge,1)
        assert challenge.cancelled and challenge.owner_id=='deleted-account' and 'Private title' not in challenge.title
        participants=session.exec(select(ChallengeParticipant)).all()
        assert len(participants)==1 and participants[0].owner_id=='bob-id'
    assert online.get('/characters',headers=headers()).status_code==403
    assert online.get('/characters/2',headers=headers('bob')).status_code==200


def test_account_deletion_is_queued_and_retried_without_exposing_profile(online,monkeypatch):
    from fastapi import HTTPException
    from app.models import AccountDeletion
    from app.services.account_deletion import process_pending
    original=online_auth.provider_request
    failing=True
    def provider(method,path,**kwargs):
        if method=='DELETE':
            if failing: raise HTTPException(503,'temporary outage')
            return {}
        return original(method,path,**kwargs)
    monkeypatch.setattr(online_auth,'provider_request',provider)
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True})
    response=online.request('DELETE','/online/account',headers=headers(),json={'confirmation':'EXCLUIR MINHA CONTA','irreversible':True})
    assert response.status_code==202 and response.json()['status']=='pending'
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.get(AccountDeletion,'alice-id') is not None
        assert session.get(Character,1).guild_public is False
        engine=session.bind
    assert online.get('/characters',headers=headers()).status_code==403
    assert online.get('/online/profiles/1',headers=headers('bob')).status_code==404
    failing=False
    process_pending(engine)
    with Session(engine) as session:
        assert session.get(AccountDeletion,'alice-id') is None and session.get(Character,1) is None
        assert session.get(Character,2) is not None


def test_account_deletion_recovers_after_local_purge_failure(online,monkeypatch):
    from app.models import AccountDeletion
    from app.services import character_cleanup
    from app.services.account_deletion import process_pending
    original_provider=online_auth.provider_request
    original_cleanup=character_cleanup.delete_character_records
    deleted=[]
    def provider(method,path,**kwargs):
        if method=='DELETE':
            deleted.append(path)
            assert kwargs['allow_not_found'] is True
            return {}
        return original_provider(method,path,**kwargs)
    def broken(*args): raise RuntimeError('temporary database failure')
    monkeypatch.setattr(online_auth,'provider_request',provider)
    monkeypatch.setattr(character_cleanup,'delete_character_records',broken)
    response=online.request('DELETE','/online/account',headers=headers(),json={'confirmation':'EXCLUIR MINHA CONTA','irreversible':True})
    assert response.status_code==202
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.get(AccountDeletion,'alice-id') and session.get(Character,1)
        engine=session.bind
    monkeypatch.setattr(character_cleanup,'delete_character_records',original_cleanup)
    process_pending(engine)
    with Session(engine) as session:
        assert session.get(AccountDeletion,'alice-id') is None and session.get(Character,1) is None
        assert session.get(Character,2) is not None
    assert deleted==['admin/users/alice-id','admin/users/alice-id']


def test_account_deletion_requires_login(online):
    assert online.request('DELETE','/online/account',json={'confirmation':'EXCLUIR MINHA CONTA','irreversible':True}).status_code==401


def test_admin_delete_accepts_only_expected_not_found(monkeypatch):
    import httpx
    from fastapi import HTTPException
    monkeypatch.setenv('SUPABASE_URL','https://auth.example.test')
    monkeypatch.setenv('SUPABASE_SERVICE_ROLE_KEY','fake-test-key')
    monkeypatch.setattr(httpx,'request',lambda *args,**kwargs:httpx.Response(404,json={'message':'not found'}))
    assert online_auth.provider_request('DELETE','admin/users/test-id',admin=True,allow_not_found=True)=={}
    with pytest.raises(HTTPException):
        online_auth.provider_request('GET','admin/users/test-id',admin=True,allow_not_found=True)


def test_new_online_characters_are_public_but_privacy_is_optional(online):
    created=online.post('/characters',headers=headers(),json={'name':'Public Newcomer'}).json()
    private=online.post('/characters',headers=headers(),json={'name':'Private Newcomer','guild_public':False}).json()
    assert created['guild_public'] is True and created['badges_public'] is False
    assert private['guild_public'] is False
    assert online.get(f"/online/profiles/{created['id']}",headers=headers('bob')).status_code==200
    assert online.get(f"/online/profiles/{private['id']}",headers=headers('bob')).status_code==404
    # Existing preferences are never rewritten by the new default.
    assert online.get('/characters/1',headers=headers()).json()['guild_public'] is False
    assert online.post('/characters',headers=headers(),json={'name':'Invalid visibility','guild_public':'false'}).status_code==422


@pytest.mark.parametrize('public',[True,False])
def test_import_visibility_is_explicit_and_does_not_change_snapshot_identity(online,public):
    snapshot={'schema_version':1,'source':'tibia-bestiary-tracker','exported_at':datetime.now(timezone.utc).isoformat(),
        'character':{'name':'Imported choice'},'bestiary':{'items':[{'name':'Dragon','kills':20}]}}
    preview=online.post('/online/imports/preview',headers=headers(),json=snapshot).json()
    result=online.post('/online/imports/confirm',headers=headers(),json={**snapshot,'guild_public':public})
    assert result.status_code==200
    char=result.json()['character']
    assert char['guild_public'] is public and char['badges_public'] is False
    assert online.get(f"/online/profiles/{char['id']}",headers=headers('bob')).status_code==(200 if public else 404)
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(SnapshotImport).where(SnapshotImport.character_id==char['id'])).one().fingerprint==preview['fingerprint']


def test_community_comparison_requires_both_selected_characters_public(online):
    online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'public':True})
    assert online.get('/online/profiles/2',headers=headers()).status_code==200
    assert online.get('/online/profiles/2/compare?mine=1',headers=headers()).status_code==403
    other=online.post('/characters',headers=headers(),json={'name':'Public Alternate'}).json()['id']
    assert online.get(f'/online/profiles/2/compare?mine={other}',headers=headers()).status_code==200
    assert online.get('/online/profiles/2/compare?mine=1',headers=headers()).status_code==403
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True})
    assert online.get('/online/profiles/2/compare?mine=1',headers=headers()).status_code==200
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':False})
    assert online.get('/online/profiles/2/compare?mine=1',headers=headers()).status_code==403
    # Even another privately owned target cannot be compared; direct profile viewing still works.
    assert online.get(f'/online/profiles/1/compare?mine={other}',headers=headers()).status_code==403
    assert online.get('/online/profiles/1',headers=headers()).status_code==200
    online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'public':False})
    assert online.get(f'/online/profiles/2/compare?mine={other}',headers=headers()).status_code==404


def test_character_profile_detail_privacy_is_opt_in_and_owner_only(online):
    online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'public':True})
    response=online.patch('/characters/2',headers=headers('bob'),json={'level':350,'vocation':'Elite Knight','gender':'male','skills':{'sword':123,'magic_level':0},'equipment':{'active_id':'active','sets':[{'id':'active','name':'Private label','slots':{'body':{'name':'Falcon Plate','catalog_name':'Falcon Plate'}}},{'id':'plan','name':'Secret purchase plan','slots':{}}],'prices':[{'name':'Falcon Plate','unit_price':9000000,'world':'Deslumbra','updated_at':'2026-12-21'}]}})
    assert response.status_code==200,response.text
    public=online.get('/online/profiles/2',headers=headers()).json()
    assert public['skills'] is None and public['equipment'] is None
    assert public['privacy']=={'equipment_public':False,'skills_public':False,'activity_public':False,'cosmetics_public':False}
    assert public['character']['public'] is True and public['character']['owned'] is False
    own=online.get('/online/profiles/2',headers=headers('bob')).json()
    assert own['skills']=={'sword':123,'magic_level':0}
    assert own['equipment']['active_id']=='equipped'
    assert 'prices' not in own['equipment']
    assert len(own['equipment']['sets'])==1
    assert 'Secret purchase plan' not in str(own)
    assert online.patch('/online/characters/2/visibility',headers=headers(),json={'skills_public':True}).status_code==404
    assert online.patch('/online/characters/99999/visibility',headers=headers(),json={'equipment_public':True}).status_code==404
    for payload in ({},{'skills_public':None},{'equipment_public':'true'},{'unknown':True}):
        assert online.patch('/online/characters/2/visibility',headers=headers('bob'),json=payload).status_code==422


def test_character_profile_shares_only_selected_details_and_revokes_immediately(online):
    assert online.patch('/characters/2',headers=headers('bob'),json={'skills':{'distance':99}}).status_code==200
    assert online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'public':True,'skills_public':True}).status_code==200
    shared=online.get('/online/profiles/2',headers=headers()).json()
    assert shared['skills']=={'distance':99} and shared['equipment'] is None
    assert online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'skills_public':False,'equipment_public':True}).status_code==200
    shared=online.get('/online/profiles/2',headers=headers()).json()
    assert shared['skills'] is None and shared['equipment']=={'active_id':None,'sets':[]}
    assert online.get('/characters/2',headers=headers()).status_code==404
    online.patch('/online/characters/2/visibility',headers=headers('bob'),json={'public':False})
    assert online.get('/online/profiles/2',headers=headers()).status_code==404
    assert online.get('/online/profiles/2/identity',headers=headers()).status_code==404
    assert online.get('/online/profiles/2/compare?mine=1',headers=headers()).status_code==404
    assert online.get('/online/profiles/2',headers=headers('bob')).status_code==200
