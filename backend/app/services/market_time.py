"""System capture clocks use aligned ten-minute windows; manual clocks stay exact."""
from datetime import datetime,timezone,timedelta
from sqlalchemy import update,or_,func,cast,Integer,text

WINDOW_SECONDS=600


def utc(value):
    if isinstance(value,str):value=datetime.fromisoformat(value.replace('Z','+00:00'))
    return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)


def approximate(value):
    value=utc(value)
    return value.replace(minute=value.minute//10*10,second=0,microsecond=0)


def label(value,now=None):
    windows=max(0,int((approximate(now or datetime.now(timezone.utc))-approximate(value)).total_seconds()//WINDOW_SECONDS))
    if windows==0:return 'Há menos de 10 minutos'
    if windows<3:return f'Há cerca de {windows*10} minutos'
    if windows<6:return 'Há menos de 1 hora'
    if windows<12:return 'Há cerca de 1 hora'
    if windows<144:return f'Há cerca de {windows//6} horas'
    days=windows//144
    return f'Há cerca de {days} '+('dia'if days==1 else'dias')


def public_clock(observed,created,now=None):
    start=approximate(observed)
    return {'observed_at':start,'created_at':approximate(created),'timestamp_precision':'10_minutes',
            'observed_window_end':start+timedelta(seconds=WINDOW_SECONDS),'recency_label':label(start,now)}


def migrate_system_clocks(connection):
    # Only the system table is changed. Fingerprints/dedup hashes do not depend
    # on the stored rounded columns, so old capture retries remain idempotent.
    from app.models import SystemMarketQuote
    table=SystemMarketQuote.__table__
    def bucket(column):
        if connection.dialect.name=='postgresql':
            return func.date_trunc('hour',column)+cast(func.floor(func.extract('minute',column)/10),Integer)*text("interval '10 minutes'")
        minute=cast(cast(func.strftime('%M',column),Integer)/10,Integer)*10
        return func.printf('%s%02d:00.000000',func.strftime('%Y-%m-%d %H:',column),minute)
    observed,created=bucket(table.c.observed_at),bucket(table.c.created_at)
    connection.execute(update(table).where(or_(table.c.observed_at!=observed,table.c.created_at!=created)).values(observed_at=observed,created_at=created))
