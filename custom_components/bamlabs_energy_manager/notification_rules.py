"""Pure advisory notification rules; no services or device actions."""
from math import isfinite

LIVE_FLAGS={'surplus':'notify_surplus','full_soc':'notify_full_soc','reserve_soc':'notify_reserve_soc',
            'high_load':'notify_high_load','load_anomaly':'notify_load_anomaly'}


def valid(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and v>=0


def live_conditions(c, values, baseline):
    load,pv,feed,grid,discharge,soc=(values.get(k) for k in ('load','pv','feed','grid','discharge','soc'))
    battery=c.get('capacity',0)>0
    soc_ok=valid(soc) and soc<=100
    reverse=c.get('charge')=='sensor.wechselrichter_battery_discharge' and c.get('discharge')=='sensor.wechselrichter_battery_charge'
    green=all(valid(x) for x in (pv,load,feed,grid)) and grid<=.02 and pv-load>.1 and feed>=c.get('notify_surplus_kw',2)
    if battery:
        green=green and valid(discharge) and discharge<=.02 and soc_ok and soc>c['reserve'] and not reverse
    tests={'surplus':green,'full_soc':battery and soc_ok and soc>=c.get('notify_full_limit',99),
           'reserve_soc':battery and soc_ok and soc<=c['reserve'],
           'high_load':valid(load) and load>=c['notify_load_limit'],
           'load_anomaly':valid(load) and valid(baseline) and baseline>0 and load>=baseline*c.get('notify_anomaly_factor',1.6) and load-baseline>=c.get('notify_anomaly_min_kw',.5)}
    return {key:bool(tests[key] and c.get(flag,False)) for key,flag in LIVE_FLAGS.items()}


def sustained(since, conditions, ts, previous, durations):
    """Missing/false conditions and missed sampling intervals reset the clock."""
    if previous is None or ts<=previous or ts-previous>150:
        since.clear()
    ready=set()
    for key,active in conditions.items():
        if not active:
            since.pop(key,None)
            continue
        since.setdefault(key,ts)
        if ts-since[key]>=durations.get(key,0)*60:
            ready.add(key)
    return ready


def may_send(key,day,ts,sent,delivery,max_daily=1,cooldown=120):
    """Daily forecast/report kinds are always limited to once per local day."""
    record=delivery.get(key,{})
    count=record.get('count',0) if record.get('day')==day else 0
    # Preserve old archives' once-per-day state even before first new send.
    if sent.get(key)==day:count=max(count,1)
    maximum=max_daily if key in LIVE_FLAGS else 1
    if count>=maximum:return False
    if key not in LIVE_FLAGS:return True
    last=record.get('last')
    return not isinstance(last,(int,float)) or not isfinite(last) or ts-last>=cooldown*60


def record_delivery(key,day,ts,sent,delivery):
    r=delivery.get(key,{})
    count=r.get('count',0) if r.get('day')==day else 0
    if sent.get(key)==day:count=max(1,count)
    delivery[key]={'day':day,'count':count+1,'last':ts}
    sent[key]=day
