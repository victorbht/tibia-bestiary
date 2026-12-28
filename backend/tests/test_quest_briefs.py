from app.services.quest_catalog import BY_SLUG
from app.services.quest_guide import BRIEFS,LOG_REFERENCES
from test_quest_access import item,put
from test_online import online,headers


def test_brief_sources_and_stage_levels_match_existing_catalogue():
    for slug,brief in BRIEFS['quests'].items():
        assert slug in BY_SLUG
        assert brief['source_url'].startswith('https://')
        assert brief['start']['npc'] and brief['start']['place']
        assert brief['purpose'] and brief['prepare'] and brief['caution']
        assert set(brief['milestone_levels']) <= {m['slug'] for m in BY_SLUG[slug]['milestones']}
        assert all(isinstance(level,int) and level>0 for level in brief['milestone_levels'].values())
    assert set(LOG_REFERENCES['quests']['thieves-guild']['milestones']) == {m['slug'] for m in BY_SLUG['thieves-guild']['milestones']}


def test_guide_does_not_invent_completion_or_a_general_yalahar_level_gate(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    quest=item(data,'service-yalahar')
    assert quest['required_level'] is None
    assert quest['guide']['reviewed_at']=='2026-12-25'
    assert next(m for m in quest['milestones'] if m['slug']=='battle')['required_level']==80
    assert next(m for m in quest['milestones'] if m['slug']=='watchmen')['required_level'] is None
    assert all(q['status']=='unknown' and not q['unlocked'] for q in data['quests'])
    assert item(data,'postman')['guide'] is None
    assert item(data,'postman')['quest_log'] is None


def test_faction_log_is_grouped_and_partial_coverage_stays_explicit(online):
    data=put(online,'djinn-blue',unlocked=['enemy-tower']).json()
    q=item(data,'djinn-blue')
    assert q['quest_log']['name']=='Factions'
    assert q['unlocked']==['enemy-tower'] and q['status']=='in_progress'
    assert next(m for m in q['milestones'] if m['slug']=='yalahar')['quest_log'] is None
    assert item(data,'djinn-green')['status']=='unknown'
    assert item(data,'thieves-guild')['guide']['start']['npc']=='Dorian'
    assert all(m['quest_log'] for m in item(data,'thieves-guild')['milestones'])
