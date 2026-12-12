from datetime import datetime,timezone,timedelta
from sqlmodel import select
from test_online import online,headers
from test_community_market import post,A
from app.main import app
from app.database import get_session
from app.models import MarketObservation,Character
from app.services.market_achievements import market_progress


def test_market_badges_deduplicate_items_days_worlds_and_accounts(online):
    post(online,shared=True)
    post(online,shared=True,world='Secura')
    post(online,'bob',shared=True)
    post(online,name='Ape Fur')
    post(online,name='Unknown invented asset',shared=True)
    post(online,name='Green Dragon Leather',buy_offer=None,sell_offer=None)
    with next(app.dependency_overrides[get_session]())as s:
        assert market_progress(s,'alice-id')=={'market_quotes':1,'market_days':1,'market_assets':1}
    badges=online.get('/online/achievements',headers=headers()).json()
    assert next(b for b in badges['items'] if b['id']=='market_quotes_1')['unlocked']
    assert not next(b for b in badges['items'] if b['id']=='market_days_3')['unlocked']
    # Editing an observed timestamp must not create a contribution day.
    row=post(online,shared=True,observed_at=(datetime.now(timezone.utc)-timedelta(days=20)).isoformat())
    with next(app.dependency_overrides[get_session]())as s:assert market_progress(s,'alice-id')['market_days']==1
    assert online.delete(A+'/observations/'+str(row['id']),headers=headers()).status_code==200


def test_market_days_and_asset_diversity_use_existing_shared_history(online):
    rows=[post(online,name=name,shared=True,reference_price=None) for name in ('Gold Token','Silver Token','TC','Ape Fur','Green Dragon Leather')]
    with next(app.dependency_overrides[get_session]())as s:
        anchor=datetime(2026,12,10,12,tzinfo=timezone.utc)
        for i,data in enumerate(rows):
            row=s.get(MarketObservation,data['id']);row.created_at=anchor-timedelta(days=i);s.add(row)
        s.commit()
        progress=market_progress(s,'alice-id')
        assert progress=={'market_quotes':5,'market_days':5,'market_assets':5}
        assert market_progress(s,'alice-id',2)['market_quotes']==0
    badges=online.get('/online/achievements',headers=headers()).json()['items']
    assert next(b for b in badges if b['id']=='market_days_3')['unlocked']
    assert next(b for b in badges if b['id']=='market_assets_5')['unlocked']
    for row in rows:online.delete(A+'/observations/'+str(row['id']),headers=headers())
    with next(app.dependency_overrides[get_session]())as s:assert market_progress(s,'alice-id')['market_quotes']==0
