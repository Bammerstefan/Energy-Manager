"""Calendar reports from measured hourly counter differences, never fill gaps."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from math import isfinite

FIELDS=('pv','load','grid','feed','charge','discharge','cost','revenue')

def report(pv, load, history, zone, period, now=None, recorder=None, reference_price=None, feed_price=None):
    tz=ZoneInfo(zone); now=(now or datetime.now(timezone.utc)).astimezone(tz)
    rows={}
    cutoff=int(now.timestamp())//3600*3600
    def numeric(x):
        return isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x)
    for t,r in (recorder or {}).items():
        if numeric(t) and t%3600==0 and t<cutoff:
            rows[t]={k:v for k,v in r.items() if k in FIELDS[:6] and numeric(v) and v>=0}
    for source, mapping in ((pv,{'a':'pv','temp':'temp'}),(load,{'a':'load','temp':'temp'}),(history,{k:k for k in FIELDS[2:]})):
        for r in source:
            if not numeric(r.get('t')) or r['t']%3600 or r['t']>=cutoff: continue
            b=rows.setdefault(r['t'],{})
            for k,v in mapping.items():
                x=r.get(k)
                if not numeric(x) or (v in FIELDS[:6] and x<0): continue
                if source is history:
                    if v in ('grid','feed'):
                        b.pop('cost' if v=='grid' else 'revenue',None)
                    if v in ('cost','revenue'):
                        energy='grid' if v=='cost' else 'feed'
                        if not numeric(r.get(energy)) or r[energy]<0: continue
                    b[v]=x
                else:
                    b.setdefault(v,x)
    def key(d):
        return d.strftime({'day':'%Y-%m-%d','month':'%Y-%m','year':'%Y'}[period])
    buckets={}
    for t,r in sorted(rows.items()):
        d=datetime.fromtimestamp(t,tz); k=key(d)
        b=buckets.setdefault(k,{'label':k,'counts':{},'matched':0,'matched_load':0,'matched_grid':0,'matched_pv':0,'matched_feed':0,'pv_feed_count':0,'temp_sum':0,'temp_count':0})
        for f in FIELDS:
            if f in r: b[f]=b.get(f,0)+r[f]; b['counts'][f]=b['counts'].get(f,0)+1
        for energy,price,name in (('grid',reference_price,'reference_cost'),('feed',feed_price,'reference_revenue')):
            if energy in r and numeric(price):
                b[name]=b.get(name,0)+r[energy]*price
                b['counts'][name]=b['counts'].get(name,0)+1
        if 'load' in r and 'grid' in r:
            b['matched']+=1; b['matched_load']+=r['load']; b['matched_grid']+=r['grid']
        if 'pv' in r and 'feed' in r:
            b['pv_feed_count']+=1; b['matched_pv']+=r['pv']; b['matched_feed']+=r['feed']
        if 'temp' in r: b['temp_sum']+=r['temp']; b['temp_count']+=1
    for b in buckets.values():
        l,g,p,f=(b[x] for x in ('matched_load','matched_grid','matched_pv','matched_feed'))
        b['autarky']=round(100*(1-g/l),1) if l>0 and 0<=g<=l else None
        b['self_use']=round(100*(1-f/p),1) if p>0 and 0<=f<=p else None
        b['net_cost']=round(b['cost']-b['revenue'],2) if b['counts'].get('cost',0)>0 and b['counts'].get('cost')==b['counts'].get('revenue')==b['counts'].get('grid')==b['counts'].get('feed') else None
        b['temperature']=round(b['temp_sum']/b['temp_count'],1) if b['temp_count'] else None
        for f in (*FIELDS,'reference_cost','reference_revenue'):
            if f in b: b[f]=round(b[f],3)
    return list(buckets.values())[::-1]
