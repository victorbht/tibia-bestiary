from datetime import datetime,timezone,timedelta
MAX=2520
BONUS=2340

def utc(value):return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)
def recovery_minutes(current,target=MAX,delay=10):
    if not all(type(v)is int for v in (current,target,delay))or not 0<=current<=MAX or not 0<=target<=MAX or not 0<=delay<=1440:raise ValueError('Confira stamina, meta e espera inicial.')
    return (delay if target>current else 0)+max(0,min(target,BONUS)-min(current,BONUS))*3+max(0,target-max(current,BONUS))*6

def estimate(initial,logout_at,at,delay=10):
    elapsed=max(0,int((utc(at)-utc(logout_at)).total_seconds()//60)-delay)
    normal=min(max(0,BONUS-initial),elapsed//3)
    elapsed-=normal*3
    # Bonus starts only after all normal stamina has recovered.
    bonus=elapsed//6 if initial+normal>=BONUS else 0
    return min(MAX,initial+normal+bonus)

def payload(row,now=None):
    now=utc(now or datetime.now(timezone.utc))
    if row is None:return {'recorded':False,'server_now':now}
    at=min(now,utc(row.online_at))if row.online_at else now
    current=estimate(row.initial_minutes,row.logout_at,at,row.delay_minutes)
    return {'recorded':True,'revision':row.revision,'initial_minutes':row.initial_minutes,'current_minutes':current,'logout_at':utc(row.logout_at),'target_minutes':row.target_minutes,'delay_minutes':row.delay_minutes,'goal_due_at':utc(row.goal_due_at),'full_due_at':utc(row.full_due_at),'online_at':utc(row.online_at)if row.online_at else None,'offline':row.online_at is None,'notifications_enabled':row.notifications_enabled,'target_reached':current>=row.target_minutes,'full':current>=MAX,'server_now':now}
