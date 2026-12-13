import copy
import json
from pathlib import Path
import pytest
from app.services.market_capture import parse_capture,integer

FIXTURES=json.loads((Path(__file__).parent/'fixtures/market_capture_anchors.json').read_text())

@pytest.mark.parametrize('fixture',FIXTURES,ids=['tc','gold','silver'])
def test_actual_captures_extract_piece_price_and_require_confirmation(fixture):
    result=parse_capture(fixture['ocr'])
    for field,value in fixture['expected'].items():assert result[field]==value
    assert result['requires_confirmation'] is True
    assert result['scope']=='visible_offers_only'
    assert result['status']=='read'
    assert result['warnings']


def test_search_name_is_not_used_as_selected_item():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    ocr['lines']=[l for l in ocr['lines']if l['text']!='Tibia Coins']
    ocr['lines'].append({'text':'Tibia Coins','confidence':1,'box':{'x':.19,'y':.66,'width':.05,'height':.01}})
    assert parse_capture(ocr)['name']is None


def test_other_numeric_columns_do_not_supply_unit_prices():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    ocr['lines'] += [{'text':'1,000','confidence':1,'box':{'x':.43,'y':.411,'width':.02,'height':.01}},
                     {'text':'47,290,000','confidence':1,'box':{'x':.55,'y':.411,'width':.04,'height':.01}}]
    assert parse_capture(ocr)['buy_offer']==47290
    ocr['lines']=[l for l in ocr['lines']if l['text']!='Piece Price']
    result=parse_capture(ocr)
    assert result['buy_offer']is None and result['sell_offer']is None


def test_low_confidence_first_price_is_not_replaced_by_a_lower_row():
    ocr=copy.deepcopy(FIXTURES[2]['ocr'])
    for line in ocr['lines']:
        if line['text']=='50,152':line['confidence']=.3
    result=parse_capture(ocr)
    assert result['buy_offer']is None and result['status']=='needs_review'


def test_crossed_quotes_and_conflicting_items_require_review():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    for line in ocr['lines']:
        if line['text']=='47,290':line['text']='147,290'
    assert parse_capture(ocr)['status']=='needs_review'
    ocr['lines'].append({'text':'Silver Token','confidence':1,'box':{'x':.19,'y':.44,'width':.05,'height':.01}})
    assert parse_capture(ocr)['name']is None


def test_prices_are_strict_integers_without_guessing_ocr_characters():
    for text in ['49,300','49.300','49300']:assert integer(text)==49300
    for text in ['49,3OO','49,30','49.300,00','-49300','0','49k','49,300 100']:assert integer(text)is None
