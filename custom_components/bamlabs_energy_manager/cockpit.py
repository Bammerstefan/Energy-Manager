"""Read-only explanation of issued predictions; matched errors only."""
from datetime import datetime
from zoneinfo import ZoneInfo
from math import isfinite
from collections import defaultdict, Counter

def number(v): return isinstance(v,(int,float)) and isfinite(v)

def cockpit(rows,hours,live,plan,timezone,now):
    tz=ZoneInfo(timezone); today=now.astimezone(tz).date(); groups=defaultdict(list); weeks=defaultdict(list); daily=[]
    for r in rows[-17520:]:
        if not all(number(r.get(k)) for k in ('t','p','a','smart')) or r['p']<.2 or r['a']<0: continue
        d=datetime.fromtimestamp(r['t'],tz); pair=(abs(r['p']-r['a']),abs(r['smart']-r['a']))
        groups[r.get('class','unknown')].append(pair); weeks[d.date().isoformat()].append(pair)
        if d.date()==today: daily.append(r)
    def stats(pairs):
        n=len(pairs); return {'count':n,'raw':round(sum(x[0] for x in pairs)/n,3),'smart':round(sum(x[1] for x in pairs)/n,3)} if n else {'count':0,'raw':None,'smart':None}
    future=[h for k,h in hours.items() if int(k)>now.timestamp() and h.get('p',0)>=.2]
    return {'today':stats([(abs(r['p']-r['a']),abs(r['smart']-r['a'])) for r in daily]),'last':daily[-1] if daily else None,'weather':{k:stats(v) for k,v in groups.items()},'trend':[{'day':k,**stats(v)} for k,v in sorted(weeks.items())[-90:]],'models':dict(Counter(h.get('model','raw') for h in future)),'live':live,'plan':plan}
