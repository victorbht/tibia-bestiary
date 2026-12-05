"""Rashid's weekly itinerary, switching at 10:00 Europe/Berlin server save."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SOURCE = 'https://www.tibiawiki.com.br/wiki/Rashid'
ZONE = ZoneInfo('Europe/Berlin')
STOPS = (
    ('Segunda-feira', 'Svargrond', 'Taverna de Dankwart, ao sul do templo.'),
    ('Terça-feira', 'Liberty Bay', 'Taverna de Lyonel, a oeste do depot.'),
    ('Quarta-feira', 'Port Hope', 'Taverna de Clyde, ao norte do barco.'),
    ('Quinta-feira', 'Ankrahmun', 'Taverna de Arito, acima do post office.'),
    ('Sexta-feira', 'Darashia', 'Taverna de Miraia, a oeste do barco.'),
    ('Sábado', 'Edron', 'Taverna de Mirabell, acima do depot.'),
    ('Domingo', 'Carlin', 'Primeiro andar acima do térreo do depot.'),
)


def daily_rashid(now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    local = now.astimezone(ZONE)
    reset = local.replace(hour=10, minute=0, second=0, microsecond=0)
    if local < reset:
        reset -= timedelta(days=1)
    day, city, location = STOPS[reset.weekday()]
    return {'day': day, 'city': city, 'location': location, 'game_date': reset.date().isoformat(),
            'next_city': STOPS[(reset.weekday()+1)%7][1],
            'reset_at': reset.isoformat(), 'next_reset_at': (reset+timedelta(days=1)).isoformat(),
            'checked_at': now.isoformat(), 'source_url': SOURCE,
            'requirement': 'Concluir The Travelling Trader Quest para negociar.'}
