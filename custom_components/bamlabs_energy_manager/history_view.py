"""Combine complete hourly counter intervals with the local history without double counting."""
from datetime import datetime
from math import isfinite
from zoneinfo import ZoneInfo

FLOW_FIELDS=('grid','feed','charge','discharge')


def _number(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and v>=0


def history_view(pv,load,history,recorder,start,end,zone,hourly):
    tz=ZoneInfo(zone)
    rows={}
    def add(t,k,v):
        if _number(t) and t%3600==0 and start<=t<end and _number(v):
            rows.setdefault(int(t),{})[k]=v
    for r in pv:
        add(r.get('t'),'forecast',r.get('p'))
        add(r.get('t'),'pv',r.get('a'))
    for r in load:
        add(r.get('t'),'load',r.get('a'))
    for r in history:
        for k in FLOW_FIELDS:
            add(r.get('t'),k,r.get(k))
        if _number(r.get('soc')) and r['soc']<=100:
            add(r.get('t'),'soc',r['soc'])
    # Prefer the completed recorder interval over the same archive hour.
    for t,r in recorder.items():
        for k in FLOW_FIELDS:
            add(t,k,r.get(k))
    buckets={}
    for t in range(start,end,3600):
        d=datetime.fromtimestamp(t,tz)
        key=t if hourly else d.date().isoformat()
        b=buckets.setdefault(key,{'label':d.strftime('%H:%M %z') if hourly else key,'expected':0})
        b['expected']+=1
        for k,v in rows.get(t,{}).items():
            if k=='soc':
                b[k]=v
            else:
                b[k]=b.get(k,0)+v
            b[k+'_count']=b.get(k+'_count',0)+1
    for b in buckets.values():
        for k in ('forecast','pv','load',*FLOW_FIELDS):
            if k in b: b[k]=round(b[k],3)
    return list(buckets.values())
