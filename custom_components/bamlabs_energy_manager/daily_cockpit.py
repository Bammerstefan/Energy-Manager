"""Read-only daily advisory summary using existing planning and battery models."""
from datetime import datetime, timedelta, time
from math import isfinite
from zoneinfo import ZoneInfo
from .planning import cautious_rows, plan_consumers
from .battery_outlook import outlook


def _valid(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and v>=0


def daily_cockpit(hours, smart_days, loads, bounds, sim, cfg, soc, now, stale=False):
    tz=ZoneInfo(cfg['timezone'])
    day=now.astimezone(tz).date()
    tomorrow=day+timedelta(days=1)
    midnight=int(datetime.combine(tomorrow,time.min,tz).timestamp())
    night_start=int(datetime.combine(day,time(18),tz).timestamp())
    night_end=int(datetime.combine(tomorrow,time(6),tz).timestamp())
    expected=int(now.timestamp())//3600*3600+7200
    count=max(0,(midnight-expected)//3600+1)
    pv=smart_days.get(day.isoformat())
    result={'as_of':int(now.timestamp()),'day':day.isoformat(),'status':'stale' if stale else 'ready',
            'pv_today':pv if _valid(pv) and not stale else None,'hours':0,'expected':count,
            'load_remaining':None,'plan':[],'reason':None,
            'night':{'status':'unavailable','start':max(night_start, int(now.timestamp())),'end':night_end}}
    if stale:
        result['reason']='Wetterprognose ist veraltet'
        return result
    if not hours or not loads:
        result['status']='missing'
        result['reason']='Solar- oder Verbrauchsprognose fehlt'
        return result
    valid_soc=_valid(soc) and soc<=100
    # The existing simulation begins with the next complete hour. Keep only a contiguous
    # prefix today, never join gaps or reserve a window spanning midnight.
    rows=[]
    for r in sorted(sim.get('rows',[]),key=lambda r:r['t']):
        if r['t']<expected:continue
        if r['t']>midnight or r['t']!=expected+len(rows)*3600:break
        rows.append(r)
    result['hours']=len(rows)
    result['load_remaining']=round(sum(r['load'] for r in rows),3) if rows else None
    if cfg.get('capacity',0)>0 and not valid_soc:
        result['status']='missing'
        result['reason']='Aktueller Akku-Ladestand fehlt oder ist ungültig'
    elif not rows:
        result['status']='missing'
        result['reason']=sim.get('reason') or 'Keine vollständigen Prognosestunden für heute'
    else:
        if len(rows)<count:
            result['status']='partial'
            result['reason']=sim.get('reason') or 'Prognose deckt nur einen Teil des restlichen Tages ab'
        consumers=[x for x in cfg.get('consumers',[]) if x.get('flexible') and x.get('entity')!=cfg.get('heater')]
        result['plan']=plan_consumers(cautious_rows(rows,bounds,cfg['timezone']),consumers,cfg)
    if not cfg.get('capacity',0):
        result['night']['status']='no_battery'
    elif valid_soc:
        b=outlook(hours,loads,bounds,cfg,soc,now,False,True,False)
        if b.get('covered_until',0)>=night_end:
            rows_night=[r for r in b.get('rows',[]) if night_start<r['t']<=night_end and r['t']>now.timestamp()]
            morning=next((r for r in rows_night if r['t']==night_end),None)
            if morning and all(_valid(r.get('cautious_grid')) and _valid(r.get('cautious_soc')) for r in rows_night):
                grid=sum(r['cautious_grid'] for r in rows_night)
                start=max(night_start,now.timestamp())
                minimum=min(r['cautious_soc'] for r in b['rows'] if start<=r['t']<=night_end)
                result['night'].update(status='ready',soc=morning['cautious_soc'],grid=round(grid,3),
                                       reserve_reached=minimum<=cfg['reserve']+1e-8)
        if result['night']['status']!='ready':
            result['night']['reason']=b.get('reason') or 'Nachtprognose nicht vollständig'
    else:
        result['night']['reason']='Aktueller Akku-Ladestand fehlt oder ist ungültig'
    return result
