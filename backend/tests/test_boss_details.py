import pytest
from app.services.boss_details import normalize_details, plain_wiki, _cached_details


def test_wiki_text_removes_nested_templates_and_preserves_link_labels():
    assert plain_wiki("Visit [[Edron|the city]] {{Map|{{Nested|x}}}} <b>carefully</b>.") == "Visit the city  carefully."
    assert plain_wiki("?") is None


def test_reference_does_not_fabricate_access_or_combat():
    result = normalize_details({"name": "Lloyd", "hitpoints": 65000, "structuredData": {"infobox": {"location": "Replica Dungeon"}, "resistanceSummary": {"energyPercent": 100, "healingPercent": 100}}}, "Lloyd")
    assert result["location"] == "Replica Dungeon"
    assert result["strategy"] is None and result["notes"] is None
    assert result["resistances"] == {"energyPercent": 100}


def test_mismatched_reference_is_rejected():
    with pytest.raises(ValueError):
        normalize_details({"name": "Rat"}, "Lloyd")


def test_failures_are_not_cached(monkeypatch):
    import app.services.boss_details as module
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise TimeoutError()
    monkeypatch.setattr(module, "urlopen", fail)
    _cached_details.cache_clear()
    for _ in range(2):
        with pytest.raises(TimeoutError):
            _cached_details("Lloyd", 1)
    assert len(calls) == 2


def test_media_markup_and_empty_map_parentheses_are_removed():
    assert plain_wiki("Room ({{Mapper Coords|1|2}}). [[File:Boss.png|left|250px]]") == "Room."


def test_bare_media_lines_are_removed_and_steps_are_readable():
    assert plain_wiki("# First step.\n# Second step.\nFile:Boss (Example)|left|250px") == "1. First step.\n2. Second step."


def test_uncertain_modifiers_are_flagged_and_invalid_values_are_omitted():
    from app.services.boss_details import normalize_resistances
    values, uncertain = normalize_resistances({"resistanceSummary": {"physicalPercent": 100, "firePercent": 0, "earthPercent": -10, "icePercent": float('nan'), "deathPercent": True, "energyPercent": 120}, "infobox": {"physicalDamageModifier": "100%?", "fireDamageModifier": "0%"}})
    assert values == {"physicalPercent": 100, "firePercent": 0, "energyPercent": 120}
    assert uncertain == ["physicalPercent"]


def test_creature_combat_reuses_reference_without_translating_or_exposing_prose(monkeypatch):
    import app.services.boss_details as module
    details = {"name": "Dragon", "resistances": {"firePercent": 0}, "resistance_uncertain": [], "source": "Source", "source_url": "https://example.test", "updated_at": None, "notes": "Original text", "strategy": "Original strategy"}
    monkeypatch.setattr(module, "_cached_details", lambda *args: (details, ()))
    value = module.get_creature_combat("Dragon")
    assert value["resistances"]["firePercent"] == 0
    assert "notes" not in value and "strategy" not in value
