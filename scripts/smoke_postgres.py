"""Integration test for a disposable PostgreSQL instance in GitHub Actions."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.update({"BESTIARY_ONLINE": "1", "SUPABASE_URL": "https://auth.example.test",
    "SUPABASE_ANON_KEY": "test", "SUPABASE_SERVICE_ROLE_KEY": "test",
    "BESTIARY_ADMIN_EMAILS": "admin@example.test"})
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlmodel import Session
from app.main import app
from app.database import engine, init_db
from app.services import online_auth

assert engine.dialect.name == "postgresql", "Use a disposable PostgreSQL database"
online_auth.provider_request = lambda *args, **kwargs: {
    "id": "pg-test-user", "email": "admin@example.test", "email_confirmed_at": "2026-01-01"}
headers = {"Authorization": "Bearer test"}
with TestClient(app) as client:
    result = client.post("/characters", headers=headers, json={"name": "Postgres Smoke Test", "world": "Yubra"})
    assert result.status_code == 200, result.text
    character_id = result.json()["id"]
    assert result.json()["is_main"] is True
    assert client.post(f"/characters/{character_id}/main", headers=headers).json()["is_main"] is True
    profile=client.patch(f'/characters/{character_id}',headers=headers,json={'gender':'female','skills':{'magic_level':91,'shielding':50}})
    assert profile.status_code==200,profile.text
    assert profile.json()['gender']=='female' and profile.json()['skills']=={'magic_level':91,'shielding':50}
    equipment={'active_id':'smoke','sets':[{'id':'smoke','name':'Smoke set','slots':{'body':{'name':'Plate Armor'}}}]}
    saved_equipment=client.patch(f'/characters/{character_id}',headers=headers,json={'equipment':equipment,'vocation':'Knight','level':100})
    assert saved_equipment.status_code==200,saved_equipment.text
    assert client.get(f'/characters/{character_id}',headers=headers).json()['equipment']['sets'][0]['slots']['body']['armor']==10
    price_response=client.put(f'/characters/{character_id}/equipment-prices',headers=headers,json={'prices':[{'name':'Zaoan Helmet','unit_price':100000}]})
    assert price_response.status_code==200,price_response.text
    assert price_response.json()['equipment']['prices'][0]['world']=='Yubra'
    from app.services.item_catalog import EQUIPMENT
    assert client.get('/items?kind=equipment',headers=headers).json()['total']==len(EQUIPMENT)
    assert client.get('/items',headers=headers).json()['reference_count']>=6500
    assert client.get('/items?kind=products',headers=headers).json()['total']>=900
    assert client.get('/items?kind=consumables&q=Strong%20Mana%20Potion',headers=headers).json()['items'][0]['name']=='Strong Mana Potion'
    assert client.patch(f'/characters/{character_id}',headers=headers,json={'skills':{'magic_level':92}}).json()['skills']=={'magic_level':92,'shielding':50}

    path = f"/characters/{character_id}"
    assert client.put(path + "/boss-objectives/1", headers=headers).status_code == 200
    assert client.get(path + "/boss-objectives", headers=headers).json() == {"boss_ids": [1]}
    assert client.get(path + "/bestiary", headers=headers).status_code == 200
    import datetime as dt
    initial_stamina=client.put(path+'/stamina',headers=headers,json={'minutes':2340,'logout_at':dt.datetime.now(dt.timezone.utc).isoformat()})
    assert initial_stamina.status_code==200,initial_stamina.text
    assert initial_stamina.json()['current_minutes']==2340
    from app.models.stamina import StaminaPushConfig
    from app.services import stamina_push
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization
    import base64
    enc=lambda value:base64.urlsafe_b64encode(value).decode().rstrip('=')
    point=ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
    device=client.post('/online/push/devices',headers=headers,json={'endpoint':'https://fcm.googleapis.com/wp/postgres-test','keys':{'p256dh':enc(point),'auth':enc(b'1234567890123456')}})
    assert device.status_code==200,device.text
    with Session(engine)as push_session:
        cfg=push_session.get(StaminaPushConfig,1);cfg.scheduler_ready=True;push_session.add(cfg);push_session.commit()
    due_record=client.put(path+'/stamina',headers=headers,json={'minutes':2519,'logout_at':(dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=7)).isoformat(),'delay_minutes':0,'notifications_enabled':True,'revision':1})
    assert due_record.status_code==200,due_record.text
    previous_sender=stamina_push.send_push
    stamina_push.send_push=lambda *args:None
    try:
        assert stamina_push.dispatch(engine)==1
        assert stamina_push.dispatch(engine)==0
    finally:stamina_push.send_push=previous_sender
    assert client.post(path+'/stamina/login',headers=headers,json={'revision':2}).json()['offline'] is False
    assert client.delete('/online/push/devices/'+str(device.json()['id']),headers=headers).status_code==200

    world_map = client.get("/world-map", headers=headers)
    assert world_map.status_code == 200 and world_map.json()["mapped_spots"] >= 35
    quests = client.put(path + "/quests/travelling-trader", headers=headers, json={"status": "in_progress", "unlocked": ["rashid"]})
    assert quests.status_code == 200, quests.text
    assert quests.json()["summary"]["unlocked"] == 1
    assert client.get(path + "/quests", headers=headers).json()["summary"]["completed"] == 0
    weekly_notice = client.get("/online/weekly-reminder", headers=headers)
    assert weekly_notice.status_code == 200 and weekly_notice.json()["due"] is True
    assert client.post("/online/weekly-reminder/acknowledge", headers=headers,
        json={"cycle_start": weekly_notice.json()["cycle_start"]}).status_code == 200
    assert client.get("/online/weekly-reminder", headers=headers).json()["due"] is False
    achievements = client.get("/online/achievements", headers=headers)
    assert achievements.status_code == 200, achievements.text
    assert achievements.json()["total"] == 80
    assert achievements.json()["secret_locked"] == 12
    assert not any(item["secret"] for item in achievements.json()["items"])
    from datetime import datetime, timezone
    board_input={"character_id":character_id,"text":"Oriental ships sighted! A trader for exotic creature products may currently be visiting Carlin, Ankrahmun or Liberty Bay.","observed_at":datetime.now(timezone.utc).isoformat()}
    assert client.post("/online/world-board/preview",headers=headers,json=board_input).status_code==200
    board=client.post("/online/world-board",headers=headers,json={**board_input,"world":"Yubra","share_author":True})
    assert board.status_code==200,board.text
    assert client.get("/online/world-board?world=Yubra",headers=headers).json()["latest"]["current"] is True
    assert next(b for b in client.get("/online/achievements",headers=headers).json()["items"] if b["id"]=="world_board_first")["unlocked"] is True
    from app.models import WorldBoardConfirmation
    with Session(engine) as session:
        session.add(WorldBoardConfirmation(report_id=board.json()['report_id'],owner_id='pg-confirming-user',author_name='Postgres Observer',observed_at=datetime.now(timezone.utc),fingerprint='postgres-confirmation'))
        session.commit()
    assert client.get('/online/world-board?world=Yubra',headers=headers).json()['latest']['confirmation_count']==1
    stage=client.post('/online/world-board/stages',headers=headers,json={'character_id':character_id,'world':'Yubra','change':'hive','stage':3,'observed_at':datetime.now(timezone.utc).isoformat(),'share_author':True})
    assert stage.status_code==200,stage.text
    stage_board=client.get('/online/world-board?world=Yubra',headers=headers).json()
    assert stage_board['stage_reports']['hive']['entries'][0]['stage']==3
    assert stage_board['latest']['id']==board.json()['report_id']
    personal_board=client.get(f'/online/world-board?world=Yubra&character_id={character_id}',headers=headers)
    assert personal_board.status_code==200,personal_board.text
    assert personal_board.json()['opportunities']['status']=='current'
    assert personal_board.json()['opportunities']['character_id']==character_id



    assert client.put(path + "/hunt-planner/weekly/targets", headers=headers, json={"creature_ids": [1]}).status_code == 200
    assert client.get(path + "/hunt-planner/weekly", headers=headers).json()["selected_ids"] == [1]
    assert client.get(path + "/world-map", headers=headers).json()["weekly_ids"] == [1]
    assert client.put(path + "/hunt-objectives/1", headers=headers).status_code == 200
    assert client.get(path + "/hunt-objectives/ids", headers=headers).json()["creature_ids"] == [1]
    assert client.get(path + "/hunt-objectives", headers=headers).json()["summary"]["saved"] == 1
    assert client.patch(path + "/goals", headers=headers, json={"daily_valid_kills": 50, "weekly_valid_kills": 300}).status_code == 200
    assert client.get(path + "/evolution?tz=UTC", headers=headers).json()["goals"]["weekly_valid_kills"] == 300
    daily_streak = client.get(path + "/streak", headers=headers)
    assert daily_streak.status_code == 200
    assert daily_streak.json()["today_target"] == 50 and daily_streak.json()["current"] == 0

    assert client.patch(path + "/bestiary/1", headers=headers, json={"kills": 0, "animus_mastery": True}).status_code == 200
    animus = client.get(path + "/bestiary/dashboard", headers=headers).json()["summary"]
    assert animus["animus_masteries"] == 1 and animus["animus_xp_bonus"] == 2
    badge_metrics = client.get("/online/achievements", headers=headers).json()["metrics"]
    assert badge_metrics["animus"] == 1 and badge_metrics["accesses"] == 1 and badge_metrics["quests"] == 0
    assert client.patch(path + "/bestiary/1", headers=headers, json={"kills": 10}).status_code == 200
    change = client.get(path + "/changes", headers=headers).json()["items"][0]
    assert client.post(path + f"/changes/{change['id']}/undo", headers=headers).status_code == 200
    bounty=client.post(path+'/planning/bounties/actions',headers=headers,json={'revision':0,'action':'credit','amount':10})
    assert bounty.status_code==200,bounty.text
    upgrade=client.post(path+'/planning/bounties/actions',headers=headers,json={'revision':1,'action':'upgrade','bonus':'damage'})
    assert upgrade.status_code==200 and upgrade.json()['data']['balance']==5,upgrade.text
    charm=client.put(path+'/planning/charms',headers=headers,json={'revision':0,'major':{'Freeze':1},'minor':{},'promotion_echoes':100})
    assert charm.status_code==200 and charm.json()['totals']['major_cost']==320,charm.text
    sheet=client.get(path+'/technical-sheet',headers=headers)
    assert sheet.status_code==200 and 'quests_and_access' in sheet.json(),sheet.text
    assert 'owner_id'not in sheet.json()['character']
    from datetime import datetime,timezone
    quote=client.post(path+'/market/observations',headers=headers,json={'name':'TC','world':'Yubra','buy_offer':50000,'sell_offer':51000,'observed_at':datetime.now(timezone.utc).isoformat()})
    assert quote.status_code==200,quote.text
    large_quote=client.post(path+'/market/observations',headers=headers,json={'name':'Soulwar item','world':'Yubra','reference_price':10_000_000_000,'observed_at':datetime.now(timezone.utc).isoformat()})
    assert large_quote.status_code==200,large_quote.text
    assert [r['name']for r in client.get(path+'/market/benchmarks',headers=headers).json()['assets']]==['Tibia Coin','Gold Token','Silver Token']
    assert client.get(path+'/market/assets?q=Soulshredder',headers=headers).json()['items'][0]['name']=='Soulshredder'
    assert client.get(path+'/market/latest?name=TC',headers=headers).json()['items'][0]['buy_offer']==50000
    insights=client.get(path+'/market/insights?worlds=Yubra',headers=headers)
    assert insights.status_code==200,insights.text
    assert any(a['key']=='tibia coin'for a in insights.json()['assets'])
    qid=quote.json()['id']
    corrected=client.put(path+f'/market/observations/{qid}',headers=headers,json={'name':'TC','world':'Yubra','buy_offer':49000,'sell_offer':51000,'observed_at':datetime.now(timezone.utc).isoformat()})
    assert corrected.status_code==200,corrected.text
    assert client.get(path+'/market/latest?name=TC',headers=headers).json()['items'][0]['buy_offer']==49000
    from app.services.community_market import backfill_shared_quotes
    os.environ['BESTIARY_MARKET_SHARED']='1'
    with Session(engine) as shared_session:
        backfill_shared_quotes(shared_session);shared_session.commit()
        assert backfill_shared_quotes(shared_session)==0
        shared_session.commit()
    assert client.put(path+f'/market/observations/{qid}/sharing',headers=headers,json={'shared':True}).status_code==200
    shared=client.get(path+'/market/latest?name=TC&scope=community',headers=headers)
    assert shared.status_code==200,shared.text
    assert shared.json()['items'][0]['buy_offer']==49000
    assert shared.json()['items'][0]['reference_price'] is None
    assert 'owner_id' not in str(shared.json())
    assert client.get(path+'/market/insights?scope=community',headers=headers).status_code==200
    market_badges=client.get('/online/achievements',headers=headers)
    assert market_badges.status_code==200,market_badges.text
    assert next(b for b in market_badges.json()['items'] if b['id']=='market_quotes_1')['unlocked']
    sword=client.get('/items?category=Sword%20Weapons&element=ice&classification=4',headers=headers).json()['items']
    assert any(i['name']=='Soulshredder'for i in sword)
    quotes=client.get(path+'/market/observations?name=TC',headers=headers)
    assert quotes.status_code==200 and quotes.json()['total']==1
    market_price = client.put(path + "/hunt-analyser/loot-items/market-price", headers=headers,
        json={"name": "gold coin", "price": 5})
    assert market_price.status_code == 200, market_price.text
    assert market_price.json()["unit_market_value"] == 5
    assert client.post(path + "/hunt-analyser/import", headers=headers,
        json={"text": "Killed Monsters:\n  12x dragon\n  1x scarlett etzel\nLooted Items:\n  20x a gold coin", "loot_adjustments": [{"name": "gold coin", "amount": 15}]}).status_code == 200
    imported_hunt = client.get(path + "/hunt-analyser/imports", headers=headers).json()[0]
    history = client.get(path + "/hunt-analyser/history?page=1&page_size=10", headers=headers)
    assert history.status_code == 200, history.text
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["summary"]["significant_kills"] == 12
    assert imported_hunt["summary"]["significant_kills"] == 12
    assert imported_hunt["summary"]["collected_gold"] == 15
    assert client.get(path + "/hunt-analyser/loot-items", headers=headers).json()["summary"]["estimated_market_value"] == 75
    edited_loot = client.patch(path + f"/hunt-analyser/imports/{imported_hunt['id']}/loot-items", headers=headers,
        json={"updates": [{"name": "gold coin", "amount": 0}]})
    assert edited_loot.status_code == 200, edited_loot.text
    assert edited_loot.json()["loot_items"] == []
    assert client.get(path + "/hunt-analyser/loot-items", headers=headers).json()["items"] == []
    for end, kills in (("10:30:00", 10), ("11:00:00", 18), ("11:30:00", 25)):
        report = f"Session data: From 2026-12-04, 10:00:00 to 2026-12-04, {end}\nKilled Monsters:\n  {kills}x dragon"
        result = client.post(path + "/hunt-analyser/import", headers=headers, json={"text": report})
        assert result.status_code == 200, result.text
    report = "Session data: From 2026-12-04, 10:00:00 to 2026-12-04, 12:00:00\nKilled Monsters:\n  30x dragon"
    result = client.post(path + "/hunt-analyser/preview", headers=headers, json={"text": report})
    assert result.status_code == 200, result.text
    assert result.json()["summary"]["total_kills"] == 5
    assert result.json()["differential"]["previous_import_count"] == 3
    recommendations = client.get(path + "/hunt-planner/recommendations?goal=xp&history_filter=all", headers=headers)
    assert recommendations.status_code == 200, recommendations.text
    assert recommendations.json()["goal"] == "xp"
    options = client.get(path + "/hunt-analyser/spots", headers=headers).json()
    assert options
    # Use a recommendation eligible for this character, not an alphabetical
    # catalogue entry that may require a seasonal event or a quest access.
    eligible = {row["slug"] for row in recommendations.json()["spots"]}
    spot = next(row["slug"] for row in options if row["slug"] in eligible)
    associated = client.patch(path + f"/hunt-analyser/imports/{imported_hunt['id']}/spot", headers=headers, json={"spot_slug": spot})
    assert associated.status_code == 200, associated.text
    observed = client.get(path + "/hunt-planner/recommendations?goal=xp&history_filter=tested", headers=headers)
    assert observed.status_code == 200, observed.text
    assert observed.json()["spots"][0]["performance"]["sessions"] == 1
    assert observed.json()["spots"][0]["performance"]["samples"][0]["id"] == imported_hunt['id']
    comparison = client.get(path + "/hunt-analyser/history", headers=headers, params={"spot_slug": spot})
    assert comparison.status_code == 200, comparison.text
    assert comparison.json()["comparison"]["sessions"] == 1
    assert client.patch(f"/online/characters/{character_id}/visibility", headers=headers, json={"public": True}).status_code == 200
    assert client.get(f"/online/profiles/{character_id}", headers=headers).status_code == 200
    assert client.delete(path, headers=headers).status_code == 200
with Session(engine) as session:
    assert session.execute(text("SELECT count(*) FROM tracker.bestiaryprogress WHERE animus_mastery IS NULL")).scalar() == 0
    assert session.execute(text('SELECT count(*) FROM tracker."character" WHERE equipment_public OR skills_public')).scalar() == 0
    assert session.execute(text("SELECT count(*) FROM information_schema.columns WHERE table_schema='tracker' AND table_name='character' AND column_name IN ('gender','skills','equipment')")).scalar()==3
    assert session.execute(text("SELECT count(*) FROM information_schema.columns WHERE table_schema='tracker' AND table_name='huntimport' AND column_name='analyser_data_json'")).scalar() == 1
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='character' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='weeklyhunttarget' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='worldboardreport' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='worldboardconfirmation' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT count(*) FROM tracker.weeklyhunttarget")).scalar() == 0
    assert session.execute(text("SELECT count(*) FROM tracker.itemmarketprice")).scalar() == 0
    assert session.execute(text("SELECT count(*) FROM tracker.bossobjective")).scalar() == 0
    assert session.execute(text("SELECT count(*) FROM tracker.questprogress")).scalar() == 0
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='questprogress' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='bossobjective' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT count(*) FROM tracker.dailygoalrule")).scalar() == 0
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='dailygoalrule' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='weeklyreminder' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='itemmarketprice' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT count(*) FROM tracker.marketobservation")).scalar()==0
    assert session.execute(text("SELECT count(*) FROM tracker.sharedmarketquote")).scalar()==0
    for stamina_table in ('characterstamina','staminadelivery','pushdevice'):
        assert session.execute(text(f'SELECT count(*) FROM tracker.{stamina_table}')).scalar()==0
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='staminapushconfig' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='sharedmarketquote' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='marketobservation' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT count(*) FROM tracker.characterplanning")).scalar()==0
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='characterplanning' AND n.nspname='tracker'")).scalar() is True
print("PostgreSQL: private schema, RLS, owned characters, hunts and profiles passed")

# This script only runs against the disposable CI database. Exercise an upgrade,
# then ensure repeat startup does not request table-altering locks during reads.
with engine.begin() as connection:
    connection.execute(text('ALTER TABLE tracker.communitychallenge DROP COLUMN target_kills'))
    connection.execute(text('ALTER TABLE tracker."character" DROP COLUMN equipment_public'))
    connection.execute(text('ALTER TABLE tracker."character" DROP COLUMN skills_public'))
    connection.execute(text('ALTER TABLE tracker."character" DROP COLUMN gender'))
    connection.execute(text('ALTER TABLE tracker."character" DROP COLUMN skills'))
    connection.execute(text('ALTER TABLE tracker."character" DROP COLUMN equipment'))
    connection.execute(text('DROP TABLE tracker.weeklyhunttarget'))
    connection.execute(text('ALTER TABLE tracker.bestiaryprogress DROP COLUMN animus_mastery'))
    connection.execute(text('ALTER TABLE tracker.huntimport DROP COLUMN analyser_data_json'))
    connection.execute(text('ALTER TABLE tracker.huntimport DROP COLUMN spot_slug'))
init_db()
with Session(engine) as session:
    assert session.execute(text("SELECT count(*) FROM tracker.bestiaryprogress WHERE animus_mastery IS NULL")).scalar() == 0
    assert session.execute(text('SELECT count(*) FROM tracker."character" WHERE equipment_public OR skills_public')).scalar() == 0
    assert session.execute(text("SELECT count(*) FROM information_schema.columns WHERE table_schema='tracker' AND table_name='character' AND column_name IN ('gender','skills','equipment')")).scalar()==3
    assert session.execute(text("SELECT count(*) FROM information_schema.columns WHERE table_schema='tracker' AND table_name='huntimport' AND column_name='analyser_data_json'")).scalar() == 1
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='weeklyhunttarget' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='worldboardreport' AND n.nspname='tracker'")).scalar() is True
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace WHERE relname='worldboardconfirmation' AND n.nspname='tracker'")).scalar() is True
with engine.connect() as reader:
    reader.execute(text('SELECT id FROM tracker."character" LIMIT 1'))
    reader.execute(text('SELECT id FROM tracker.creature LIMIT 1'))
    reader.execute(text('SELECT target_kills FROM tracker.communitychallenge LIMIT 1'))
    init_db()
    assert reader.execute(text("SELECT count(*) FROM information_schema.columns WHERE table_schema='tracker' AND table_name='huntimport' AND column_name='spot_slug'")).scalar() == 1
print("PostgreSQL: legacy challenge goals migrated; repeat startup allowed concurrent readers")

# Public reference translations survive new sessions and concurrent duplicate saves.
from app.services.translation_cache import cached_translations, save_translations
from app.services.boss_translation import translation_key
with Session(engine) as session:
    source={'strategy':'Attack once.'}
    translated={'strategy':'Ataque uma vez.','original_texts':source,'translated_fields':['strategy']}
    save_translations(session,translated,())
    save_translations(session,translated,())
    assert cached_translations(session,source,())[translation_key(source['strategy'],())]=='Ataque uma vez.'
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid=relnamespace WHERE relname='referencetranslation' AND n.nspname='tracker'")).scalar() is True
print('PostgreSQL: persistent public translation cache, idempotent saves and RLS passed')

# Published descriptions stay available with external providers disabled.
from app.services import boss_details as published_boss_details
original_reference_fetch=published_boss_details._cached_details
try:
    def no_reference_request(*args,**kwargs):raise AssertionError('Published descriptions must not fetch externally')
    published_boss_details._cached_details=no_reference_request
    with Session(engine)as session:
        result=published_boss_details.get_boss_details('Scarlett Etzel',session=session)
        assert result['text_language']=='pt-BR' and result['description_mode']=='stored'
        assert not result['untranslated_fields'] and result['strategy']
finally:
    published_boss_details._cached_details=original_reference_fetch
print('PostgreSQL: published Portuguese boss descriptions available without external reference calls')



# Shared public item references use a schema-aware PostgreSQL upsert, not player loot.
from app.services import item_catalog
import json
class ItemSource:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self):return json.dumps({'name':'Green Dragon Leather','droppedBy':['Dragon'],'additionalAttributes':{'entries':[]}}).encode()
original_item_fetch=item_catalog.urlopen
original_item_reference=item_catalog.REFERENCES.get('green dragon leather')
if original_item_reference:item_catalog.REFERENCES['green dragon leather']={k:v for k,v in original_item_reference.items()if k!='details'}
item_catalog.urlopen=lambda *args,**kwargs:ItemSource()
try:
    with Session(engine) as session:
        reference=item_catalog.details(session,'Green Dragon Leather')
        assert reference['dropped_by']==['Dragon']
        assert item_catalog.details(session,'Green Dragon Leather')==reference
        assert session.execute(text("SELECT count(*) FROM tracker.itemreference WHERE item_name='green dragon leather'")).scalar()==1
        assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid=relnamespace WHERE relname='itemreference' AND n.nspname='tracker'")).scalar() is True
finally:
    item_catalog.urlopen=original_item_fetch
    if original_item_reference:item_catalog.REFERENCES['green dragon leather']=original_item_reference
print('PostgreSQL: shared item reference cache, persistent prices and RLS passed')

# Capture ingestion is atomic and idempotent on PostgreSQL, including deletion tombstones.
from datetime import datetime, timezone, timedelta
from app.services.market_capture import parse_capture
capture_fixture=json.loads((Path(__file__).resolve().parents[1]/'backend/tests/fixtures/market_capture_anchors.json').read_text())[0]
with TestClient(app) as client:
    created=client.post('/characters',headers=headers,json={'name':'Capture API Smoke','world':'Deslumbra'})
    assert created.status_code==200,created.text
    capture_cid=created.json()['id']
    now=datetime.now(timezone.utc)-timedelta(minutes=10)
    capture=parse_capture(capture_fixture['ocr'])
    capture.update(source_file='capture.png',source_sha256='a'*64,observed_at=now.isoformat(),timestamp_source='filename_assumed_timezone')
    batch={'confirmed':True,'preview':{'format':'tibia-market-capture-preview','version':1,'preview_only':True,
        'world':'Deslumbra','timezone':'America/Sao_Paulo','generated_at':now.isoformat(),'captures':[capture]}}
    url=f'/characters/{capture_cid}/market/captures'
    response=client.post(url,headers=headers,json=batch)
    assert response.status_code==200,response.text
    assert response.json()['imported']==1
    assert client.post(url,headers=headers,json=batch).json()['duplicates']==1
    oid=response.json()['items'][0]['observation_id']
    assert client.delete(f'/characters/{capture_cid}/market/observations/{oid}',headers=headers).status_code==200
    assert client.post(url,headers=headers,json=batch).json()['items'][0]['status']=='previously_deleted'
    assert client.delete(f'/characters/{capture_cid}',headers=headers).status_code==200
with Session(engine) as session:
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid=relnamespace WHERE relname='marketcapturereceipt' AND n.nspname='tracker'")).scalar() is True
print('PostgreSQL: capture API ingestion, replay deduplication, tombstones, cleanup and RLS passed')

# Impersonal collector quotes use separate tables and remain after character deletion.
with TestClient(app) as client:
    credential=client.post('/admin/market/collectors',headers=headers,json={'name':'System smoke','worlds':['Deslumbra']})
    assert credential.status_code==200,credential.text
    collector=credential.json();collector_headers={'Authorization':'Bearer '+collector['token']}
    batch['preview']['captures'][0]['source_sha256']='b'*64
    result=client.post('/market/captures',headers=collector_headers,json=batch)
    assert result.status_code==200,result.text
    assert result.json()['imported']==1
    assert client.post('/market/captures',headers=collector_headers,json=batch).json()['duplicates']==1
    viewer=client.post('/characters',headers=headers,json={'name':'System Market Viewer','world':'Deslumbra'})
    assert viewer.status_code==200,viewer.text
    viewer_id=viewer.json()['id']
    history=client.get(f'/characters/{viewer_id}/market/observations?scope=community&world=Deslumbra',headers=headers)
    assert history.status_code==200,history.text
    rows=history.json()['items']
    assert any(r['source']=='system_capture'and r['author_name']=='Coletor do sistema'for r in rows)
    hunt=client.post(f'/characters/{viewer_id}/hunt-analyser/import',headers=headers,json={'text':'Raw XP Gain: 100\nXP Gain: 150\nLoot: 50\nSupplies: 100\nKilled Monsters:\n  1x dragon'})
    assert hunt.status_code==200,hunt.text
    evolution=client.get(f'/characters/{viewer_id}/evolution',headers=headers)
    assert evolution.status_code==200,evolution.text
    metrics=evolution.json()['summary']['hunt_metrics']
    assert metrics['xp_gain']=={'total':150,'known_hunts':1}and metrics['profit']=={'total':-50,'known_hunts':1}
    from app.services.hunt_spots import available_spots
    confirmed=available_spots()[0].slug
    from app.models import HuntImport
    from sqlmodel import select
    with Session(engine)as performance_session:
        recorded_hunt=performance_session.exec(select(HuntImport).where(HuntImport.character_id==viewer_id)).one()
        recorded_hunt.spot_slug=confirmed;recorded_hunt.duration_seconds=1800
        performance_session.add(recorded_hunt);performance_session.commit()
    weekly=client.get(f'/characters/{viewer_id}/hunt-performance/weekly',headers=headers)
    assert weekly.status_code==200,weekly.text
    entry=weekly.json()['items'][0]
    assert entry['current']['sessions']==1 and entry['current']['raw_xp_gain']['per_hour']==200
    assert entry['current']['profit']['per_hour']==-100
    span=weekly.json()['periods']['current']
    filtered=client.get(f'/characters/{viewer_id}/hunt-analyser/history',headers=headers,params={'spot_slug':confirmed,'since':span['start_at'],'until':span['end_at_exclusive'],'page_size':1})
    assert filtered.status_code==200,filtered.text
    assert filtered.json()['total']==1 and filtered.json()['comparison']['raw_xp_gain']['per_hour']==entry['current']['raw_xp_gain']['per_hour']

    assert client.delete(f'/characters/{viewer_id}',headers=headers).status_code==200
    assert client.delete(f'/admin/market/collectors/{collector["id"]}',headers=headers).status_code==200
    assert client.post('/market/captures/check',headers=collector_headers,json=batch).status_code==401
with Session(engine)as session:
    assert session.execute(text("SELECT count(*) FROM tracker.systemmarketquote WHERE source_sha256=:hash"),{'hash':'b'*64}).scalar()==1
    for name in ('marketcollector','systemmarketquote'):
        assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid=relnamespace WHERE relname=:name AND n.nspname='tracker'"),{'name':name}).scalar()is True
print('PostgreSQL: impersonal collector API, shared history, revocation and RLS passed')

with TestClient(app) as client:
    assert client.get('/online/live-monitor/preferences',headers=headers).json()=={'layout':'compact'}
    assert client.patch('/online/live-monitor/preferences',headers=headers,json={'layout':'radial'}).json()=={'layout':'radial'}
    assert client.get('/online/live-monitor/preferences',headers=headers).json()=={'layout':'radial'}
    assert client.patch('/online/live-monitor/preferences',headers=headers,json={'layout':'invalid'}).status_code==422
with Session(engine) as session:
    assert session.execute(text("SELECT relrowsecurity FROM pg_class JOIN pg_namespace n ON n.oid=relnamespace WHERE relname='livemonitorpreference' AND n.nspname='tracker'")).scalar() is True
print('PostgreSQL: account live monitor preference persistence and RLS passed')

# System-only clock migration is portable and preserves manual exact clocks.
from app.services.market_time import migrate_system_clocks,approximate
from app.models import MarketCollector,SystemMarketQuote,MarketObservation,Character
from datetime import datetime,timezone
from sqlmodel import select
with Session(engine)as session:
    key=session.exec(select(MarketCollector)).first()
    exact=datetime(2026,12,12,12,17,42,654321,tzinfo=timezone.utc)
    system=SystemMarketQuote(collector_id=key.id,fingerprint='clock-smoke',source_sha256='f'*64,payload_hash='clock-smoke',item_name='gold token',display_name='Gold Token',world='Deslumbra',buy_offer=1,sell_offer=2,observed_at=exact,created_at=exact)
    character=Character(name='Clock Smoke',owner_id='pg-test-user');session.add(character);session.flush()
    manual=MarketObservation(character_id=character.id,item_name='gold token',display_name='Gold Token',world='Deslumbra',buy_offer=1,sell_offer=2,observed_at=exact)
    session.add(system);session.add(manual);session.commit();system_id=system.id;manual_id=manual.id
    migrate_system_clocks(session.connection());session.commit();session.expire_all()
    assert session.get(SystemMarketQuote,system_id).observed_at.replace(tzinfo=timezone.utc)==approximate(exact)
    assert session.get(MarketObservation,manual_id).observed_at.replace(tzinfo=timezone.utc)==exact
    migrate_system_clocks(session.connection());session.commit()
print('PostgreSQL: coarse system clocks, legacy migration, idempotence and precise manual clocks passed')

# Collector run reports never persist exact clocks or raw client diagnostics.
with TestClient(app)as client:
    created=client.post('/admin/market/collectors',headers=headers,json={'name':'Run reporting smoke','worlds':['Deslumbra']}).json()
    auth={'Authorization':'Bearer '+created['token']}
    run={'run_key':'pg_run_test_12345','world':'Deslumbra','group':'imbuement','status':'partial','sequence':1,'items':[{'name':'Rope Belt','state':'needs_review','issue':'reading'}]}
    response=client.post('/market/collector/runs',headers=auth,json=run);assert response.status_code==200,response.text
    assert client.post('/market/collector/runs',headers=auth,json=run).json()['duplicate']
    monitor=client.get('/admin/market/collector-monitor?group=imbuement',headers=headers);assert monitor.status_code==200,monitor.text
    assert monitor.json()['runs'][0]['counts']['needs_review']==1
    with engine.connect()as connection:
        assert connection.execute(text("SELECT relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='tracker' AND c.relname='collectorrun'")).scalar()
        row=connection.execute(text('SELECT started_at,updated_at FROM tracker.collectorrun WHERE run_key=:key'),{'key':run['run_key']}).one()
        assert all(value.minute%10==0 and value.second==0 for value in row)
print('PostgreSQL: collector run reports, coarse clocks, receipts and RLS passed')


# Remote discards are administrator-only, isolated by collector and confirmed asynchronously.
with TestClient(app)as client:
    monitor=client.get('/admin/market/collector-monitor?group=imbuement',headers=headers).json()
    rid=next(r['id']for r in monitor['runs']if r['items']and r['items'][0]['name']=='Rope Belt')
    response=client.post(f'/admin/market/collector-monitor/runs/{rid}/discard',headers=headers,json={'names':['Rope Belt']})
    assert response.status_code==200,response.text
    command=client.get('/market/collector/discards?world=Deslumbra',headers=auth).json()['commands'][0]
    ack={'world':'Deslumbra','id':command['id'],'status':'applied'}
    assert client.post('/market/collector/discards',headers=auth,json=ack).json()['saved']
    assert client.post('/market/collector/discards',headers=auth,json=ack).json()['duplicate']
    result=client.get('/admin/market/collector-monitor?group=imbuement',headers=headers).json()
    assert next(r for r in result['runs']if r['id']==rid)['counts']['discarded']==1
    with engine.connect()as connection:
        assert connection.execute(text("SELECT relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='tracker' AND c.relname='collectordiscard'")).scalar()
        clocks=connection.execute(text('SELECT created_at,updated_at FROM tracker.collectordiscard WHERE id=:id'),{'id':command['id']}).one()
        assert all(value.minute%10==0 and value.second==0 for value in clocks)
print('PostgreSQL: remote discard requests, collector acknowledgement, coarse clocks and RLS passed')

with TestClient(app)as client:
    report={'run_key':'pg_empty_offers_12345','world':'Deslumbra','group':'imbuement','status':'completed','sequence':1,'items':[{'name':'Damselfly Wing','state':'no_offers','issue':None}]}
    response=client.post('/market/collector/runs',headers=auth,json=report)
    assert response.status_code==200,response.text
    view=client.get('/admin/market/collector-monitor?group=imbuement',headers=headers).json()
    row=next(r for r in view['runs']if r['items']and r['items'][0]['name']=='Damselfly Wing')
    assert row['counts']['no_offers']==1 and row['counts']['needs_review']==row['counts']['sent']==0
print('PostgreSQL: empty offers are distinct from failed readings and sent quotes')

# Empty order books are persisted as liquidity, never as zero-price quotes.
with TestClient(app)as client:
    import hashlib
    liquidity_cid=client.post('/characters',headers=headers,json={'name':'Liquidity Smoke','world':'Deslumbra'}).json()['id']
    liquidity_digest=hashlib.sha256(b'liquidity-pg-smoke').hexdigest()
    capture={'name':'Basic Void Scroll','buy_offer':None,'sell_offer':None,'status':'no_offers','empty_sides':['buy_offer','sell_offer'],'warnings':[],'evidence':{},'requires_confirmation':True,'scope':'visible_offers_only','source_file':'smoke_empty.png','source_sha256':liquidity_digest,'observed_at':datetime.now(timezone.utc).isoformat(),'timestamp_source':'filename_assumed_timezone'}
    batch={'confirmed':True,'preview':{'format':'tibia-market-capture-preview','version':1,'preview_only':True,'world':'Deslumbra','timezone':'America/Sao_Paulo','generated_at':datetime.now(timezone.utc).isoformat(),'captures':[capture]}}
    response=client.post('/market/collector/availability',headers=auth,json=batch);assert response.status_code==200,response.text
    assert client.post('/market/collector/availability',headers=auth,json=batch).json()['items'][0]['status']=='duplicate'
    result=client.get(f'/characters/{liquidity_cid}/market/insights?scope=community',headers=headers)
    assert result.status_code==200,result.text
    assert any(r['display_name']=='Basic Void Scroll'and r['availability_state']=='no_offers'for r in result.json()['liquidity_signals'])
    with engine.connect()as connection:
        assert connection.execute(text("SELECT relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='tracker' AND c.relname='systemmarketavailability'")).scalar()
        row=connection.execute(text("SELECT buy_offer,sell_offer,observed_at,created_at FROM tracker.systemmarketavailability WHERE source_sha256=:digest"),{'digest':liquidity_digest}).one()
        assert row[0]is row[1]is None and all(t.minute%10==0 and t.second==0 for t in row[2:])
print('PostgreSQL: market availability, null sides, public liquidity signals, dedup, coarse clocks and RLS passed')

# A transfer changes both owners' progress in one transaction and keeps the hunt.
with TestClient(app)as client:
    transfer_source=client.post('/characters',headers=headers,json={'name':'Transfer Source','world':'Yubra'}).json()['id']
    transfer_destination=client.post('/characters',headers=headers,json={'name':'Transfer Destination','world':'Yubra'}).json()['id']
    response=client.post(f'/characters/{transfer_source}/hunt-analyser/import',headers=headers,json={'text':'Killed Monsters:\n 7x dragon'})
    assert response.status_code==200,response.text
    transfer_hid=client.get(f'/characters/{transfer_source}/hunt-analyser/history',headers=headers).json()['items'][0]['id']
    transfer_url=f'/characters/{transfer_source}/hunt-analyser/imports/{transfer_hid}/transfer'
    draft=client.post(transfer_url+'/preview',headers=headers,json={'destination_character_id':transfer_destination})
    assert draft.status_code==200,draft.text
    response=client.post(transfer_url,headers=headers,json={'destination_character_id':transfer_destination,'token':draft.json()['token']})
    assert response.status_code==200,response.text
    assert client.get(f'/characters/{transfer_source}/hunt-analyser/history',headers=headers).json()['total']==0
    detail=client.get(f'/characters/{transfer_destination}/hunt-analyser/imports/{transfer_hid}',headers=headers)
    assert detail.status_code==200,detail.text
    assert detail.json()['summary']['significant_kills']==7
    for cid,expected in ((transfer_source,0),(transfer_destination,7)):
        rows=client.get(f'/characters/{cid}/bestiary',headers=headers).json()['items']
        assert next(r for r in rows if r['name']=='Dragon')['kills']==expected
    with engine.connect()as connection:
        ledger=connection.execute(text('SELECT progress_json FROM tracker.huntimport WHERE id=:id'),{'id':transfer_hid}).scalar()
        import json
        assert json.loads(ledger)['version']==1
print('PostgreSQL: atomic hunt transfer, linked baselines, both progress totals and preserved hunt identity passed')

# Coincident clocks can be independent sessions; an explicit review is required.
with TestClient(app)as client:
    report=lambda count,start,end:f'Session data: From 2026-12-18, {start} to 2026-12-18, {end}\nKilled Monsters:\n {count}x dragon'
    response=client.post(f'/characters/{transfer_source}/hunt-analyser/import',headers=headers,json={'text':report(4,'10:00:00','11:00:00')})
    assert response.status_code==200,response.text
    hid=client.get(f'/characters/{transfer_source}/hunt-analyser/history',headers=headers).json()['items'][0]['id']
    response=client.post(f'/characters/{transfer_destination}/hunt-analyser/import',headers=headers,json={'text':report(2,'10:30:00','11:30:00')})
    assert response.status_code==200,response.text
    url=f'/characters/{transfer_source}/hunt-analyser/imports/{hid}/transfer'
    draft=client.post(url+'/preview',headers=headers,json={'destination_character_id':transfer_destination,'overlap_mode':'distinct'})
    assert draft.status_code==200,draft.text
    assert len(draft.json()['overlapping_hunts'])==1
    body={'destination_character_id':transfer_destination,'token':draft.json()['token'],'overlap_mode':'distinct'}
    assert client.post(url,headers=headers,json=body).status_code==409
    response=client.post(url,headers=headers,json={**body,'confirm_distinct_sessions':True})
    assert response.status_code==200,response.text
    rows=client.get(f'/characters/{transfer_destination}/bestiary',headers=headers).json()['items']
    assert next(r for r in rows if r['name']=='Dragon')['kills']==13
    assert client.get(f'/characters/{transfer_destination}/hunt-analyser/history',headers=headers).json()['total']==3
print('PostgreSQL: overlapping-session review, mandatory acknowledgement and preserved destination progress passed')

# Accumulated sessions transfer only the unrecorded difference; duplicates only
# correct the source and never create an empty destination hunt.
with TestClient(app)as client:
    source=client.post('/characters',headers=headers,json={'name':'Delta Source'}).json()['id']
    target=client.post('/characters',headers=headers,json={'name':'Delta Target'}).json()['id']
    text=lambda n,end:f'Session data: From 2026-12-18, 10:00:00 to 2026-12-18, {end}\nXP Gain: {n*100}\nLoot: {n*10}\nSupplies: {n}\nBalance: {n*9}\nKilled Monsters:\n {n}x dragon\nLooted Items:\n {n}x a gold coin'
    total=text(10,'12:00:00');previous=text(4,'11:00:00')
    for cid,report in ((source,total),(target,previous)):
        result=client.post(f'/characters/{cid}/hunt-analyser/import',headers=headers,json={'text':report});assert result.status_code==200,result.text
    hid=client.get(f'/characters/{source}/hunt-analyser/history',headers=headers).json()['items'][0]['id']
    url=f'/characters/{source}/hunt-analyser/imports/{hid}/transfer'
    draft=client.post(url+'/preview',headers=headers,json={'destination_character_id':target})
    assert draft.status_code==200,draft.text
    assert draft.json()['difference']['transferred_kills']==6
    response=client.post(url,headers=headers,json={'destination_character_id':target,'token':draft.json()['token']})
    assert response.status_code==200,response.text
    detail=client.get(f'/characters/{target}/hunt-analyser/imports/{hid}',headers=headers).json()
    assert detail['summary']['total_kills']==6 and detail['summary']['xp_gain']==600 and detail['summary']['duration_seconds']==3600
    rows=client.get(f'/characters/{target}/bestiary',headers=headers).json()['items']
    assert next(r for r in rows if r['name']=='Dragon')['kills']==10
    assert client.post(f'/characters/{source}/hunt-analyser/import',headers=headers,json={'text':total}).status_code==200
    duplicate=client.get(f'/characters/{source}/hunt-analyser/history',headers=headers).json()['items'][0]['id']
    url=f'/characters/{source}/hunt-analyser/imports/{duplicate}/transfer'
    draft=client.post(url+'/preview',headers=headers,json={'destination_character_id':target})
    assert draft.status_code==200,draft.text
    assert draft.json()['difference']['fully_covered']
    response=client.post(url,headers=headers,json={'destination_character_id':target,'token':draft.json()['token']})
    assert response.status_code==200,response.text
    assert client.get(f'/characters/{source}/hunt-analyser/history',headers=headers).json()['total']==0
    assert client.get(f'/characters/{target}/hunt-analyser/history',headers=headers).json()['total']==2
print('PostgreSQL: differential transfer, accumulated metadata, source cleanup and full-coverage dedup passed')

# A later snapshot from the same analyser start covers the smaller mistaken hunt.
with TestClient(app)as client:
    source=client.post('/characters',headers=headers,json={'name':'Cumulative Prefix Source'}).json()['id']
    target=client.post('/characters',headers=headers,json={'name':'Cumulative Prefix Target'}).json()['id']
    report=lambda n,end:f'Session data: From 2026-12-20, 15:44:30 to 2026-12-20, {end}\nXP Gain: {n*100}\nLoot: {n*10}\nSupplies: {n}\nBalance: {n*9}\nKilled Monsters:\n {n}x dragon\nLooted Items:\n {n}x a gold coin'
    for cid,payload in ((source,report(370,'16:36:37')),(target,report(581,'17:08:52'))):
        result=client.post(f'/characters/{cid}/hunt-analyser/import',headers=headers,json={'text':payload});assert result.status_code==200,result.text
    hid=client.get(f'/characters/{source}/hunt-analyser/history',headers=headers).json()['items'][0]['id']
    url=f'/characters/{source}/hunt-analyser/imports/{hid}/transfer'
    draft=client.post(url+'/preview',headers=headers,json={'destination_character_id':target})
    assert draft.status_code==200,draft.text
    assert draft.json()['difference']['fully_covered']and draft.json()['difference']['transferred_kills']==0
    response=client.post(url,headers=headers,json={'destination_character_id':target,'token':draft.json()['token']})
    assert response.status_code==200,response.text
    assert client.get(f'/characters/{source}/hunt-analyser/history',headers=headers).json()['total']==0
    assert client.get(f'/characters/{target}/hunt-analyser/history',headers=headers).json()['total']==1
    rows=client.get(f'/characters/{target}/bestiary',headers=headers).json()['items']
    assert next(row for row in rows if row['name']=='Dragon')['kills']==581
print('PostgreSQL: verified cumulative-prefix coverage removes only mistaken source progress')

# Equipment saves enforce the character's current vocation, level and real item stats.
with TestClient(app)as client:
    cid=client.post('/characters',headers=headers,json={'name':'Equipment Compatibility Smoke','vocation':'Elder Druid','level':400}).json()['id']
    options=client.get(f'/characters/{cid}/equipment-options?picker=true',headers=headers).json()
    assert not any(row['name']=='Plain Carving Wand'for row in options['items'])
    assert all(not row['vocations']or 'druid'in row['vocations']for row in options['items'])
    set_for=lambda name:{'active_id':'gear','sets':[{'id':'gear','name':'Equipment','slots':{'body':{'name':name}}}]}
    response=client.patch(f'/characters/{cid}',headers=headers,json={'equipment':set_for('Falcon Plate')})
    assert response.status_code==422,response.text
    response=client.patch(f'/characters/{cid}',headers=headers,json={'equipment':set_for('Plate Armor')})
    assert response.status_code==200,response.text
    assert response.json()['equipment']['sets'][0]['slots']['body']['armor']==10
    assert client.get(f'/characters/{cid}/equipment-options?picker=true',headers=headers).json()['issues']==[]
print('PostgreSQL: vocation-aware equipment selection, rejection and catalogue normalization passed')

# Public quote moderation preserves personal records and signed availability IDs.
with TestClient(app)as client:
    cid=client.post('/characters',headers=headers,json={'name':'Market Quality Smoke','world':'Antica'}).json()['id']
    path=f'/characters/{cid}/market'
    result=client.post(path+'/observations',headers=headers,json={'name':'Gold Token','world':'Antica','buy_offer':100,'sell_offer':150,'observed_at':dt.datetime.now(dt.timezone.utc).isoformat(),'shared':True})
    assert result.status_code==200,result.text
    public=client.get(path+'/observations?scope=community&name=Gold%20Token',headers=headers).json()['items'][0]
    report=client.post(path+'/reports',headers=headers,json={'quote_id':public['id'],'version':public['version'],'reason':'price'})
    assert report.status_code==200,report.text
    result=client.post(f"/admin/market/reports/{report.json()['id']}/resolve",headers=headers,json={'decision':'exclude','revision':0,'note':'Isolated smoke test'})
    assert result.status_code==200,result.text
    assert public['id']not in [row['id']for row in client.get(path+'/latest?scope=community&name=Gold%20Token',headers=headers).json()['items']]
    assert client.get(path+'/observations',headers=headers).json()['total']==1
    from app.models import MarketQuoteReport,MarketQuoteModeration
    with Session(engine)as session:
        row=MarketQuoteReport(owner_id='pg-test-user',quote_id=-1000000000001,quote_version='a'*64,snapshot_json='{}',reason='other')
        session.add(row);session.commit();session.refresh(row);assert row.quote_id==-1000000000001
        decision=MarketQuoteModeration(quote_id=row.quote_id,quote_version=row.quote_version,decision='keep',note='Smoke audit')
        session.add(decision);session.commit();session.refresh(decision);assert decision.quote_id==row.quote_id
print('PostgreSQL: community report moderation, preserved personal quotes and signed BigInteger IDs passed')

with TestClient(app)as client:
    guide=client.get('/online/onboarding',headers=headers)
    assert guide.status_code==200,guide.text
    assert guide.json()['steps'][0]['done']
    hidden=client.patch('/online/onboarding',headers=headers,json={'action':'dismiss','revision':guide.json()['revision']})
    assert hidden.status_code==200 and hidden.json()['mode']=='dismissed',hidden.text
    again=client.get('/online/onboarding',headers=headers).json()
    assert again['mode']=='dismissed'and again['revision']==hidden.json()['revision']
    from app.models import AccountOnboarding
    with Session(engine)as session:
        assert session.get(AccountOnboarding,'pg-test-user').dismissed
print('PostgreSQL: private account onboarding and persistent dismissal passed')
