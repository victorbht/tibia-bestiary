from datetime import datetime, timezone
from app.services.daily_rashid import daily_rashid
from test_online import online,headers


def test_itinerary_changes_at_server_save_not_midnight():
    # Monday in winter: 10:00 CET = 09:00 UTC = 06:00 Brasilia.
    before=daily_rashid(datetime(2026,12,7,8,59,59,tzinfo=timezone.utc))
    after=daily_rashid(datetime(2026,12,7,9,tzinfo=timezone.utc))
    assert before['city']=='Carlin' and before['game_date']=='2026-12-06'
    assert after['city']=='Svargrond' and after['game_date']=='2026-12-07'
    assert after['next_city']=='Liberty Bay'


def test_summer_time_and_daylight_transition():
    # In European summer the reset is one hour earlier in UTC/Brazil.
    assert daily_rashid(datetime(2026,7,6,7,59,tzinfo=timezone.utc))['city']=='Carlin'
    assert daily_rashid(datetime(2026,7,6,8,tzinfo=timezone.utc))['city']=='Svargrond'
    saturday=daily_rashid(datetime(2026,3,28,12,tzinfo=timezone.utc))
    assert saturday['next_reset_at']=='2026-03-29T10:00:00+02:00'
    assert daily_rashid(datetime(2026,3,29,8,tzinfo=timezone.utc))['city']=='Carlin'
    autumn=daily_rashid(datetime(2026,10,24,12,tzinfo=timezone.utc))
    assert autumn['next_reset_at']=='2026-10-25T10:00:00+01:00'


def test_every_stop_and_week_rollover():
    expected=['Svargrond','Liberty Bay','Port Hope','Ankrahmun','Darashia','Edron','Carlin']
    for i,city in enumerate(expected):
        item=daily_rashid(datetime(2026,12,7+i,12,tzinfo=timezone.utc))
        assert item['city']==city
        assert item['next_city']==expected[(i+1)%7]


def test_daily_rashid_route_is_fresh_and_has_source(online):
    assert online.get('/daily-rashid').status_code==401
    result=online.get('/daily-rashid',headers=headers())
    assert result.status_code==200 and result.headers['cache-control']=='no-store'
    assert result.json()['source_url'].endswith('/wiki/Rashid')
