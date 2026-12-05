import io
import json
import pytest
from app.services import boss_translation as module


@pytest.fixture(autouse=True)
def clear_translation_cache():
    module.translate_reference.cache_clear()
    yield
    module.translate_reference.cache_clear()


def mocked_translation(monkeypatch, translated):
    requests = []
    def respond(request, timeout):
        requests.append(request.full_url)
        return io.BytesIO(json.dumps([[[translated]]]).encode())
    monkeypatch.setattr(module, "urlopen", respond)
    return requests


def test_protects_game_names_and_keeps_numbers(monkeypatch):
    calls = mocked_translation(monkeypatch, "Use ZXQTERM0QXZ e cause 7500 de dano a ZXQTERM1QXZ.")
    result = module.translate_reference("Use Galthen's Chestplate and deal 7500 damage to Scarlett Etzel.", ("Galthen's Chestplate", "Scarlett Etzel"))
    assert result == "Use Galthen's Chestplate e cause 7500 de dano a Scarlett Etzel."
    assert "Galthen" not in calls[0] and "Scarlett" not in calls[0]
    assert module.translate_reference("Use Galthen's Chestplate and deal 7500 damage to Scarlett Etzel.", ("Galthen's Chestplate", "Scarlett Etzel")) == result
    assert len(calls) == 1


def test_collects_linked_names_and_unlinked_quests():
    terms = module.reference_terms("Lloyd", {"notes": "Part of Forgotten Knowledge Quest and [[Cobra Bastion]].", "strategy": "Use Galthen's Chestplate."})
    assert {"Lloyd", "Forgotten Knowledge Quest", "Cobra Bastion", "Galthen's Chestplate"} <= set(terms)


def test_alone_place_name_needs_no_translation_request(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Game name must not require translation")
    monkeypatch.setattr(module, "urlopen", fail)
    assert module.translate_reference("Cobra Bastion", ("Cobra Bastion",)) == "Cobra Bastion"


def test_rejects_changed_numbers_and_damaged_placeholders(monkeypatch):
    mocked_translation(monkeypatch, "Cause 500 de dano.")
    with pytest.raises(module.TranslationUnavailable):
        module.translate_reference("Deal 7500 damage.")
    mocked_translation(monkeypatch, "Ataque a Scarlett.")
    with pytest.raises(module.TranslationUnavailable):
        module.translate_reference("Attack Scarlett Etzel.", ("Scarlett Etzel",))


def test_failure_keeps_original_and_can_retry(monkeypatch):
    count = []
    def fail(*args, **kwargs):
        count.append(1)
        raise TimeoutError()
    monkeypatch.setattr(module, "urlopen", fail)
    original = {"name": "Lloyd", "location": "A room.", "strategy": None, "notes": None, "spawn_type": "Triggered"}
    result = module.localize_boss_details(original)
    assert result["location"] == "A room."
    assert result["spawn_type"] == "Acionado por mecanismo ou evento"
    assert result["untranslated_fields"] == ["location"]
    assert result["original_texts"]["spawn_type"] == "Triggered"
    assert result["text_language"] == "mixed"
    module.localize_boss_details(original)
    assert len(count) == 4  # One bounded retry per request; failures remain retryable.
    assert original["spawn_type"] == "Triggered"


def test_missing_source_text_is_not_invented():
    result = module.localize_boss_details({"name": "Lloyd", "location": None, "strategy": None, "notes": None, "spawn_type": None})
    assert result["strategy"] is None
    assert result["translated_fields"] == [] and result["untranslated_fields"] == []


def test_empty_or_malformed_translation_is_not_accepted(monkeypatch):
    mocked_translation(monkeypatch, "")
    with pytest.raises(module.TranslationUnavailable):
        module.translate_reference("Attack once.")


def test_names_with_connectors_and_game_units_are_preserved_without_english_verbs():
    terms = module.reference_terms("Lloyd", {"strategy": "Throw Galthen's Chestplate. Stand within 2-3 sqm. Visit The Order of the Cobra. Complete Feaster of Souls Quest."})
    assert {"Galthen's Chestplate", "The Order of the Cobra", "Feaster of Souls Quest", "2-3 sqm"} <= set(terms)
    assert "Throw Galthen's Chestplate" not in terms
    assert "Visit The Order of the Cobra" not in terms


def test_file_markup_is_not_a_game_name():
    terms = module.reference_terms("Lloyd", {"notes": "[[File:Example.png|left|250px]]"})
    assert terms == ("Lloyd",)


def test_capitalized_instructions_do_not_become_untranslated_game_names():
    terms = module.reference_terms("Scarlett Etzel", {"strategy": "Lure Scarlett away. Rotate The Mirrors. Throw Galthen's Chestplate."})
    assert "Lure Scarlett" not in terms
    assert "Rotate The Mirrors" not in terms
    assert "Galthen's Chestplate" in terms


def test_long_text_is_split_into_bounded_requests_without_losing_numbers(monkeypatch):
    from urllib.parse import urlparse,parse_qs
    seen=[]
    def respond(request,timeout):
        value=parse_qs(urlparse(request.full_url).query)['q'][0]
        seen.append(value)
        assert len(value.encode())<=1200
        return io.BytesIO(json.dumps([[[value.replace('Attack','Ataque').replace('damage','dano')]]]).encode())
    monkeypatch.setattr(module,'urlopen',respond)
    text=('Attack Lloyd for 123 damage. '*100)
    translated=module.translate_reference(text,('Lloyd',))
    assert len(seen)>1 and translated.count('Lloyd')==100
    assert module.numbers(translated)==module.numbers(text)


def test_spacing_in_protected_tokens_is_recoverable_but_duplicates_are_rejected(monkeypatch):
    mocked_translation(monkeypatch,'Ataque zxq term 0 qxz.')
    assert module.translate_reference('Attack Lloyd.',('Lloyd',))=='Ataque Lloyd.'
    module.translate_reference.cache_clear()
    mocked_translation(monkeypatch,'Ataque ZXQTERM0QXZ e ZXQTERM0QXZ.')
    with pytest.raises(module.TranslationUnavailable):module.translate_reference('Attack Lloyd.',('Lloyd',))


def test_transient_failure_retries_once_but_rate_limit_does_not(monkeypatch):
    from urllib.error import HTTPError
    calls=[]
    def temporary(request,timeout):
        calls.append(1)
        if len(calls)==1:raise TimeoutError()
        return io.BytesIO(json.dumps([[['Ataque uma vez.']]]).encode())
    monkeypatch.setattr(module,'urlopen',temporary)
    assert module.translate_reference('Attack once.')=='Ataque uma vez.'
    assert len(calls)==2
    module.translate_reference.cache_clear();calls.clear()
    def limited(request,timeout):
        calls.append(1);raise HTTPError(request.full_url,429,'limited',{},None)
    monkeypatch.setattr(module,'urlopen',limited)
    with pytest.raises(HTTPError):module.translate_reference('Attack once.')
    assert len(calls)==1


def test_unchanged_prose_is_not_reported_as_translated(monkeypatch):
    mocked_translation(monkeypatch,'Attack once.')
    with pytest.raises(module.TranslationUnavailable):module.translate_reference('Attack once.')


def test_composite_spawn_types_are_local_and_need_no_network(monkeypatch):
    monkeypatch.setattr(module,'urlopen',lambda *args,**kwargs:pytest.fail('Unnecessary request'))
    result=module.localize_boss_details({'spawn_type':'Regular, Raid'})
    assert result['spawn_type']=='Regular, Invasão'


@pytest.mark.parametrize('payload',[['provider error'],{'error':'unavailable'},[[['texto'],7]],[[[123]]]])
def test_provider_error_shapes_never_become_a_successful_translation(monkeypatch,payload):
    monkeypatch.setattr(module,'urlopen',lambda *args,**kwargs:io.BytesIO(json.dumps(payload).encode()))
    with pytest.raises(module.TranslationUnavailable):module.translate_reference('Attack once.')
