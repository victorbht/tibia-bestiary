"""Read-only health probe: HTTP success is not evidence of recent market prices."""
import math
import re
from datetime import datetime, timezone, timedelta
import httpx

BASE_URL = 'https://api.tibiamarket.top'
ASSETS = {22118: 'Tibia Coin', 22721: 'Gold Token', 22516: 'Silver Token'}


def probe_world(world, *, client=None, now=None, max_age_hours=24):
    if not isinstance(world, str) or not re.fullmatch(r'[A-Za-z]{2,40}', world):
        raise ValueError('Selecione um mundo válido.')
    now = now or datetime.now(timezone.utc)
    own_client = client is None
    client = client or httpx.Client(timeout=12, follow_redirects=False,
                                   headers={'User-Agent': 'TibiaTracker/1.0 (market source probe)'})
    report = {'source': 'tibiamarket', 'source_url': BASE_URL + '/docs', 'world': world,
              'checked_at': now.isoformat(), 'max_age_hours': max_age_hours,
              'status': 'unavailable', 'quotes': [], 'rejected': 0,
              'source_last_scan': None, 'message': None}
    try:
        def get(path, params):
            response = client.get(BASE_URL + path, params=params)
            response.raise_for_status()
            if len(response.content) > 100_000:
                raise ValueError('Resposta excessiva.')
            data = response.json()
            if not isinstance(data, list):
                raise ValueError('Formato inesperado.')
            return data
        worlds = get('/world_data', {'servers': world})
        found = next((row for row in worlds if isinstance(row, dict) and str(row.get('name', '')).lower() == world.lower()), None)
        if found is None:
            report.update(status='unsupported', message='A fonte não retornou este mundo.')
            return report
        report['world'] = found['name']
        # This upstream field has no explicit timezone; keep it raw, not a claimed UTC instant.
        report['source_last_scan'] = found.get('last_update')
        data = get('/market_values', {'server': found['name'], 'item_ids': ','.join(str(i) for i in ASSETS), 'limit': len(ASSETS)})
        seen = set()
        for row in data:
            try:
                if not isinstance(row, dict) or type(row.get('id')) is not int or row['id'] not in ASSETS or row['id'] in seen:
                    raise ValueError('Item inesperado.')
                timestamp = row.get('time')
                if type(timestamp) not in (int, float) or not math.isfinite(timestamp) or timestamp <= 0:
                    raise ValueError('Data inválida.')
                observed = datetime.fromtimestamp(timestamp, timezone.utc)
                if observed > now + timedelta(minutes=5):
                    raise ValueError('Data futura.')
                def price(side):
                    value = row.get(side, -1)
                    if value is None or type(value) is int and value == -1:
                        return None
                    if type(value) is not int or not 0 <= value <= 1_000_000_000_000:
                        raise ValueError('Preço inválido.')
                    return value
                buy, sell = price('buy_offer'), price('sell_offer')
                if buy is None and sell is None or buy is not None and sell is not None and buy > sell:
                    raise ValueError('Sem ofertas comparáveis.')
                seen.add(row['id'])
                report['quotes'].append({'name': ASSETS[row['id']], 'external_id': row['id'],
                    'buy_offer': buy, 'sell_offer': sell, 'observed_at': observed.isoformat(),
                    'stale': observed < now - timedelta(hours=max_age_hours)})
            except (ValueError, TypeError, OverflowError, OSError):
                report['rejected'] += 1
        quotes = report['quotes']
        report['status'] = 'available' if quotes and all(not q['stale'] for q in quotes) and len(quotes) == len(ASSETS) else 'partial' if any(not q['stale'] for q in quotes) else 'stale' if quotes else 'no_data'
        report['message'] = 'Diagnóstico somente leitura; nenhuma cotação foi inserida no Mercado.'
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        report['message'] = 'Fonte indisponível ou com resposta incompatível. Nenhum preço foi importado.'
    finally:
        if own_client:
            client.close()
    return report
