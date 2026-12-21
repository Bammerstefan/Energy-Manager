"""Read-only energy balance using aligned, completed local calendar days."""
from datetime import datetime, timedelta, time
from math import isfinite
from zoneinfo import ZoneInfo

KEYS = ('pv','load','grid','feed','charge','discharge')
SECTIONS = ('Energiebilanz','Netzbezugsprofil','Messdatenqualität')
SOURCES = {'pv':'yield_total','load':'load_total','grid':'grid_total','feed':'feed_total',
           'charge':'charge_total','discharge':'discharge_total'}


def valid(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and v>=0


def period(now, zone, days):
    tz=ZoneInfo(zone)
    today=now.astimezone(tz).date()
    def midnight(d): return int(datetime.combine(d,time.min,tz).timestamp())
    return [(today-timedelta(days=i),midnight(today-timedelta(days=i)),midnight(today-timedelta(days=i-1)))
            for i in range(days,0,-1)]


def ratio(a,b):
    # No fabricated zero, no clamping impossible results.
    if b<=0 or a<0 or a>b: return None
    return round(100*(1-a/b),1)


def balance(pv,load,history,recorder,cfg,now,days,available):
    tz=ZoneInfo(cfg['timezone'])
    dates=period(now,cfg['timezone'],days)
    start,end=dates[0][1],dates[-1][2]
    allowed=set(available)
    rows={}
    def add(t,k,v):
        if k in allowed and valid(t) and t%3600==0 and start<=t<end and valid(v):
            rows.setdefault(int(t),{})[k]=v
    for source,k in ((pv,'pv'),(load,'load')):
        for r in source: add(r.get('t'),k,r.get('a'))
    for r in history:
        for k in ('grid','feed','charge','discharge'): add(r.get('t'),k,r.get(k))
    # HA statistics for the currently configured entity take precedence.
    for t,r in recorder.items():
        for k,v in r.items(): add(t,k,v)
    daily=[]
    coverage={k:0 for k in KEYS}
    buckets=[{'hour':h,'count':0,'grid':0.,'load':0.,'expected':0} for h in range(24)]
    for date,a,b in dates:
        expected=(b-a)//3600
        counts={k:0 for k in KEYS}; totals={k:0. for k in KEYS}
        for t in range(a,b,3600):
            r=rows.get(t,{})
            h=datetime.fromtimestamp(t,tz).hour
            bucket=buckets[h];bucket['expected']+=1
            for k,v in r.items():
                counts[k]+=1;totals[k]+=v
            if 'load' in r and 'grid' in r:
                bucket['count']+=1;bucket['load']+=r['load'];bucket['grid']+=r['grid']
        for k in KEYS: coverage[k]+=counts[k]
        complete={k:totals[k] if counts[k]==expected else None for k in KEYS}
        daily.append({'date':date.isoformat(),'expected':expected,'counts':counts,
                      **{k:round(v,3) if v is not None else None for k,v in complete.items()},
                      'autarky':ratio(complete['grid'],complete['load']) if complete['grid'] is not None and complete['load'] is not None else None,
                      'self_use':ratio(complete['feed'],complete['pv']) if complete['feed'] is not None and complete['pv'] is not None else None})
    def aggregate(a,b):
        matched=[r for r in daily if r[a] is not None and r[b] is not None]
        total_a=sum(r[a] for r in matched);total_b=sum(r[b] for r in matched)
        return {'days':len(matched),'numerator':round(total_a,3) if matched else None,
                'denominator':round(total_b,3) if matched else None,'percent':ratio(total_a,total_b) if matched else None}
    for b in buckets:
        n=b['count']
        g,l=b.pop('grid'),b.pop('load')
        b['grid_mean']=round(g/n,3) if n else None
        b['load_mean']=round(l/n,3) if n else None
    result={'as_of':int(now.timestamp()),'days':days,'start':dates[0][0].isoformat(),'end':dates[-1][0].isoformat()}
    hidden=cfg.get('hidden_sections',[])
    if SECTIONS[0] not in hidden:
        result['balance']={'autarky':aggregate('grid','load'),'self_use':aggregate('feed','pv'),
                           'daily':daily,'storage':{k:{'days':sum(r[k] is not None for r in daily),
                                'kwh':round(sum(r[k] for r in daily if r[k] is not None),3) if any(r[k] is not None for r in daily) else None} for k in ('charge','discharge')}}
    if SECTIONS[1] not in hidden:
        result['profile']=buckets
    if SECTIONS[2] not in hidden:
        result['quality']={'expected':(end-start)//3600,'counts':coverage,'configured':list(available)}
    return result
