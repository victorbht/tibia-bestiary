from app.services.boss_debates import get_boss_debate
from app.services.boss_details import get_boss_details
from test_online import online


def test_oberon_pairs_are_complete_distinct_and_copyable_without_formatting():
    guide=get_boss_debate('Grand Master Oberon')
    rows=guide['entries']
    assert len(rows)==9
    for field in ('id','phrase','answer'):assert len({r[field]for r in rows})==9
    assert all(r['answer']==r['answer'].strip()and '\n'not in r['answer']and len(r['answer'])<=255 for r in rows)
    assert all(r['answer'].isascii()for r in rows)
    by_id={r['id']:r for r in rows}
    assert by_id['ultah']['phrase']=="ULTAH SALID'AR, ESDO LO!"
    assert by_id['ultah']['answer']=='SEHWO ASIMO, TOLIDO ESD'
    assert by_id['knights']['answer']=='Then why are we fighting alone right now?'
    assert by_id['people']['answer']=='Even before they smell your breath?'
    assert len(guide['sources'])>=2


def test_debate_is_separate_from_translated_prose_and_does_not_leak_to_other_bosses():
    data=get_boss_details('Grand Master Oberon')
    assert data['text_language']=='pt-BR'and data['untranslated_fields']==[]
    assert data['debate']==get_boss_debate('GRAND MASTER OBERON')
    assert get_boss_debate('Scarlett Etzel')is None
    data['debate']['entries'][0]['answer']='Changed by consumer'
    assert get_boss_debate('Grand Master Oberon')['entries'][0]['answer']!='Changed by consumer'


def test_oberon_details_endpoint_exposes_debate_without_a_network_dependency(online,monkeypatch):
    from test_online import headers
    from app.database import get_session
    from app.main import app
    from app.models import Boss
    from app.services import boss_details
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        boss=Boss(name='Grand Master Oberon');session.add(boss);session.commit();session.refresh(boss);boss_id=boss.id
    finally:sessions.close()
    def offline(*args,**kwargs):raise AssertionError('Debate must be available offline')
    monkeypatch.setattr(boss_details,'_cached_details',offline)
    response=online.get(f'/bosses/{boss_id}/details',headers=headers())
    assert response.status_code==200,response.text
    assert len(response.json()['debate']['entries'])==9
