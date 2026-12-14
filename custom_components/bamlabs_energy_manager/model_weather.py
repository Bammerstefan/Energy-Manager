"""Independent weather candidates, scored only on archived issued predictions."""
from math import isfinite
from statistics import median
from datetime import datetime, timezone

SOURCES=('best_match','icon_seamless','gfs_seamless','temperature_estimate')

def scores(rows):
    out={}
    for name in SOURCES[1:]:
        pairs=[(r['weather_candidates']['best_match'],r['weather_candidates'][name],r['a']) for r in rows[-2000:] if isinstance(r.get('a'),(int,float)) and r.get('weather_candidates',{}).get('best_match',0)>=.2 and name in r.get('weather_candidates',{})][-720:]
        if pairs:
            base=sum(abs(b-a) for b,c,a in pairs)/len(pairs); err=sum(abs(c-a) for b,c,a in pairs)/len(pairs)
            out[name]={'count':len(pairs),'mae':round(err,4),'baseline':round(base,4),'relative':err/base if base else None}
    return out

def choose(candidates,stats):
    eligible=[k for k in candidates if k in stats and stats[k]['count']>=48 and stats[k]['relative'] is not None and stats[k]['relative']<.98]
    return min(eligible,key=lambda k:stats[k]['relative']) if eligible else 'best_match'

def temperature_candidate(h, noct=45, coeff=-.4):
    # Approximate cell temperature; nominal coefficient and NOCT, not a measured module temperature.
    t=h.get('temp'); p=h.get('p'); g=h.get('direct_radiation'); d=h.get('diffuse_radiation')
    if not all(isinstance(v,(int,float)) and isfinite(v) for v in (t,p,g,d)): return None
    cell=t+max(0,g+d)*(noct-20)/800
    return round(p*max(.75,min(1.15,1+coeff/100*(cell-25))),4)

def diagnostics(rows):
    valid=[r for r in rows if r.get('p',0)>=.5 and isinstance(r.get('a'),(int,float)) and r.get('cloud',100) is not None and r['cloud']<25]
    now=datetime.now(timezone.utc).timestamp(); recent=[r['a']/r['p'] for r in valid if now-30*86400<=r['t']<=now]; previous=[r['a']/r['p'] for r in valid if now-60*86400<=r['t']<now-30*86400]
    return {'recent_count':len(recent),'previous_count':len(previous),'recent_ratio':round(median(recent),3) if len(recent)>=20 else None,'previous_ratio':round(median(previous),3) if len(previous)>=20 else None,'warning':len(recent)>=20 and len(previous)>=20 and median(recent)<.85*median(previous)}
