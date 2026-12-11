"""Conservative intraday correction from completed, archived hours only."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from math import isfinite, exp

def realtime(hours, rows, timezone, now, actual_today=None):
    tz=ZoneInfo(timezone); day=now.astimezone(tz).date(); ts=now.timestamp()
    boundary=int(ts)//3600*3600
    recent=[r for r in rows if boundary-4*3600<=r['t']<boundary and datetime.fromtimestamp(r['t'],tz).date()==day and r.get('p',0)>=.2 and isinstance(r.get('a'),(int,float)) and isfinite(r['a']) and r['a']>=0]
    expected=sum(r.get('models',{}).get('raw',r['p']) for r in recent)
    ratio=max(.35,min(1.65,(sum(r['a'] for r in recent)+2)/(expected+2))) if len(recent)>=2 and expected>=1 and max(r['t'] for r in recent)==boundary-3600 else 1
    out={}; days={}; remaining=0; full_remaining=0; covered=0
    for k,h in sorted(hours.items(),key=lambda x:int(x[0])):
        end=int(k); d=datetime.fromtimestamp(end-1,tz).date(); base=h.get('smart',h['p']); value=base
        if d==day and end>ts:
            # Apply live ratio relative to raw, blending back to learned baseline.
            weight=exp(-max(0,end-ts-3600)/10800) if ratio!=1 else 0
            value=max(0,base*(1-weight)+h['p']*ratio*weight)
            remaining+=value*min(1,(end-ts)/3600); full_remaining+=value; covered+=1
        out[k]={**h,'smart':round(value,4),'baseline_smart':base}
        days[d.isoformat()]=days.get(d.isoformat(),0)+value
    actual_ok=isinstance(actual_today,(int,float)) and isfinite(actual_today) and actual_today>=0
    today=day.isoformat(); total=actual_today+remaining if actual_ok and covered else None
    if total is not None: days[today]=total
    return out,{k:round(v,2) for k,v in days.items()},dict(factor=round(ratio,3),samples=len(recent),remaining=round(remaining,3) if covered else None,today=round(total,3) if total is not None else None,actual=actual_today if actual_ok else None)

def weather_scores(rows):
    result={}
    for r in rows[-4000:]:
        if r.get('p',0)<.2 or not isinstance(r.get('a'),(int,float)):continue
        k=r.get('class','unknown'); b=result.setdefault(k,{'count':0,'raw':0.,'selected':0.,'selected_count':0})
        b['count']+=1;b['raw']+=abs(r['p']-r['a'])
        if isinstance(r.get('smart'),(int,float)):
            b['selected']+=abs(r['smart']-r['a']);b['selected_count']+=1
    for b in result.values():
        b['raw']=round(b['raw']/b['count'],3);b['selected']=round(b['selected']/b['selected_count'],3) if b['selected_count'] else None
    return result
