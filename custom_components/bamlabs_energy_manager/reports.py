"""Calendar reports from measured hourly counter differences, never fill gaps."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from math import isfinite

FIELDS=('pv','load','grid','feed','charge','discharge','cost','revenue')

def report(pv, load, history, zone, period, now=None, recorder=None, reference_price=None, feed_price=None, pro=False):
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
    buckets=_aggregate(rows,tz,period,reference_price,feed_price)
    if pro:
        current=period_label(now,period)
        buckets.setdefault(current,empty_bucket(current))
        # Historical comparisons use whole adjacent calendar periods; the ongoing
        # period uses the same elapsed number of real hours in its predecessor.
        for label,b in list(buckets.items()):
            start,end=period_window(label,period,zone)
            elapsed=max(0,(min(end,cutoff)-start)//3600)
            b.update(start=start,end=min(end,cutoff),expected=elapsed,total_hours=(end-start)//3600)
            previous_label=period_label(datetime.fromtimestamp(start-1,tz),period)
            ps,pe=period_window(previous_label,period,zone)
            pc=pe if cutoff>=end else min(pe,ps+elapsed*3600)
            prior_hours=(pc-ps)//3600
            if cutoff>=end:
                prior=buckets.get(previous_label,empty_bucket(previous_label))
            else:
                prior=_aggregate({t:rows[t] for t in range(ps,pc,3600) if t in rows},tz,period,reference_price,feed_price).get(previous_label,empty_bucket(previous_label))
            # Never recursively nest comparisons.
            b['prior']={k:v for k,v in prior.items() if k not in ('prior','start','end','expected','total_hours')}
            b['prior'].update(start=ps,end=pc,expected=prior_hours,total_hours=(pe-ps)//3600)
    return sorted(buckets.values(),key=lambda x:x['label'],reverse=True)


def period_label(d,period):
    if period=='week':
        y,w,_=d.isocalendar()
        return f'{y:04d}-W{w:02d}'
    return d.strftime({'day':'%Y-%m-%d','month':'%Y-%m','year':'%Y'}[period])


def period_window(label,period,zone):
    """Calendar boundaries, including ISO weeks and 23/25-hour local days."""
    if period=='day':
        first=date.fromisoformat(label); last=first+timedelta(days=1)
    elif period=='week':
        first=date.fromisocalendar(int(label[:4]),int(label[6:]),1);last=first+timedelta(days=7)
    elif period=='month':
        first=date.fromisoformat(label+'-01');last=date(first.year+int(first.month==12),first.month%12+1,1)
    elif period=='year':
        first=date(int(label),1,1);last=date(first.year+1,1,1)
    else: raise ValueError('Ungültiger Zeitraum')
    if period_label(first,period)!=label: raise ValueError('Ungültige Zeitraumauswahl')
    tz=ZoneInfo(zone)
    return tuple(int(datetime.combine(d,time.min,tz).timestamp()) for d in (first,last))


def empty_bucket(k):
    return {'label':k,'counts':{},'matched':0,'matched_load':0,'matched_grid':0,'matched_pv':0,'matched_feed':0,'pv_feed_count':0,'temp_sum':0,'temp_count':0}


def _aggregate(rows,tz,period,reference_price,feed_price):
    def numeric(x):
        return isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x)
    buckets={}
    for t,r in sorted(rows.items()):
        d=datetime.fromtimestamp(t,tz); k=period_label(d,period)
        b=buckets.setdefault(k,empty_bucket(k))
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
    return buckets


def consumer_totals(stats,devices,start,end):
    """Read-only counter deltas. One measurement source may not rank twice."""
    expected=max(0,(end-start)//3600)
    result=[]
    for device in devices:
        factor=.001 if device['unit']=='Wh' else 1
        values={}
        for r in stats.get(device['sensor'],[]):
            t=r.get('start'); v=r.get('sum')
            if hasattr(t,'timestamp'):t=t.timestamp()
            if not isinstance(t,(int,float)) or not isfinite(t) or not isinstance(v,(int,float)) or not isfinite(v):continue
            if t>1e11:t/=1000
            if start-3600<=t<end and t%3600==0:values[int(t)]=v
        good=[(v-values[t-3600])*factor for t,v in values.items() if t>=start and t-3600 in values and v>=values[t-3600]]
        result.append({**device,'hours':len(good),'expected':expected,'kwh':round(sum(good),3) if good else None})
    return result
