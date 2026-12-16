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


def test_only_first_row_matters_even_if_lower_rows_are_uncertain_or_more_extreme():
    ocr=copy.deepcopy(FIXTURES[0]['ocr'])
    sell=next(line for line in ocr['lines']if line['text']=='49,300')
    buy=next(line for line in ocr['lines']if line['text']=='47,290')
    ocr['lines'] += [
        {**sell,'text':'unreadable','confidence':.2,'box':{**sell['box'],'y':sell['box']['y']+.04}},
        {**sell,'text':'1','box':{**sell['box'],'y':sell['box']['y']+.06}},
        {**buy,'text':'999,999','box':{**buy['box'],'y':buy['box']['y']+.04}}]
    result=parse_capture(ocr)
    assert result['sell_offer']==49300 and result['buy_offer']==47290 and result['status']=='read'
    assert all(e['visible_rows_read']==1 and e['uncertain_rows']==0 for e in result['evidence'].values())


def test_missing_or_malformed_first_row_never_falls_back_to_second_row():
    for mode in ('missing','malformed'):
        ocr=copy.deepcopy(FIXTURES[0]['ocr'])
        first=next(row for row in ocr['lines']if row['text']=='49,300')
        ocr['lines'].append({**first,'text':'49,301','box':{**first['box'],'y':first['box']['y']+.025}})
        if mode=='missing':ocr['lines'].remove(first)
        else:first['text']='49,3OO'
        result=parse_capture(ocr)
        assert result['sell_offer']is None and result['status']=='needs_review'


def test_conflicting_first_cell_reads_are_not_chosen_by_price():
    ocr=copy.deepcopy(FIXTURES[0]['ocr']);first=next(row for row in ocr['lines']if row['text']=='49,300')
    ocr['lines'].append({**first,'text':'49,900'})
    result=parse_capture(ocr)
    assert result['sell_offer']is None and result['status']=='needs_review'


TALL_FIXTURES=json.loads((Path(__file__).parent/'fixtures/market_tall_window_prices.json').read_text())

@pytest.mark.parametrize('fixture',TALL_FIXTURES,ids=lambda f:f['expected']['name'])
def test_first_prices_in_taller_window_use_aligned_table_header_height(fixture):
    result=parse_capture(fixture['ocr'],fixture['selection'])
    assert result['status']=='read'
    for k,value in fixture['expected'].items():assert result[k]==value


@pytest.mark.parametrize('mode',['missing','malformed','uncertain','conflict'])
def test_taller_window_never_uses_second_row_or_other_columns(mode):
    fixture=copy.deepcopy(TALL_FIXTURES[0]);ocr=fixture['ocr']
    first=next(l for l in ocr['lines']if l['text']=='631')
    if mode=='missing':ocr['lines'].remove(first)
    elif mode=='malformed':first['text']='63I'
    elif mode=='uncertain':first['confidence']=.3
    else:ocr['lines'].append({**first,'text':'632'})
    result=parse_capture(ocr,fixture['selection'])
    assert result['sell_offer']is None and result['status']=='needs_review'


EMPTY_FIXTURES=json.loads((Path(__file__).parent/'fixtures/market_empty_buy_offers.json').read_text())

@pytest.mark.parametrize('fixture',EMPTY_FIXTURES,ids=lambda f:f['selection']['name'])
def test_confirmed_empty_table_is_not_a_failed_read_or_invented_zero(fixture):
    result=parse_capture(fixture['ocr'],fixture['selection'])
    assert result['status']=='no_offers'and result['buy_offer']is None
    assert result['sell_offer']in (30,300)
    assert 'buy_offer'not in result['evidence']
    assert any('Sem ofertas visíveis de compra'in s for s in result['warnings'])
    unknown=copy.deepcopy(fixture['ocr']);unknown.pop('empty_sides')
    assert parse_capture(unknown,fixture['selection'])['status']=='needs_review'


def test_empty_marker_cannot_override_visible_conflicting_price_evidence():
    fixture=copy.deepcopy(EMPTY_FIXTURES[0]);ocr=fixture['ocr']
    header=next(l['box']for l in ocr['lines']if l['text']=='Piece Price'and l['box']['y']>.4)
    ocr['lines'].append({'text':'1O','confidence':.3,'box':{**header,'y':header['y']+header['height']*1.2}})
    result=parse_capture(ocr,fixture['selection'])
    assert result['status']=='needs_review'and result['buy_offer']is None


RED_FIRST_ROWS=json.loads((Path(__file__).parent/'fixtures/market_red_first_rows.json').read_text())

@pytest.mark.parametrize('fixture',RED_FIRST_ROWS,ids=lambda f:f['expected']['name'])
def test_red_first_rows_and_short_headers_do_not_select_the_second_offer(fixture):
    result=parse_capture(fixture['ocr'],fixture['selection'])
    assert result['status']=='read'
    for field,value in fixture['expected'].items():assert result[field]==value


@pytest.mark.parametrize('mode',['missing','uncertain','conflicting'])
def test_red_first_row_must_not_fall_back_to_a_lower_offer(mode):
    fixture=copy.deepcopy(RED_FIRST_ROWS[-1]);ocr=fixture['ocr']
    parsed=parse_capture(ocr,fixture['selection'])
    box=parsed['evidence']['buy_offer']['box']
    first=[r for r in ocr['lines']if r['box']==box]
    assert first
    if mode=='missing':ocr['lines']=[r for r in ocr['lines']if r not in first]
    elif mode=='uncertain':
        for row in first:row['confidence']=.3
    else:ocr['lines'].append({**first[0],'text':'999'})
    result=parse_capture(ocr,fixture['selection'])
    assert result['buy_offer']is None and result['status']=='needs_review'
