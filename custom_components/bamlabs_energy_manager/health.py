from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from statistics import median
from math import isfinite
from .model_weather import diagnostics

def health(pv, load, storage, config):
    now=datetime.now(timezone.utc).timestamp()
    tz=ZoneInfo(config['timezone'])
    def valid(v): return isinstance(v,(int,float)) and isfinite(v) and v>=0
    def night(lo,hi):
        return [r['a'] for r in load if lo<=r['t']<hi and datetime.fromtimestamp(r['t'],tz).hour in (1,2,3,4) and valid(r.get('a'))]
    recent=night(now-7*86400,now); prior=night(now-35*86400,now-7*86400)
    a=median(recent) if len(recent)>=12 else None; b=median(prior) if len(prior)>=24 else None
    pairs=[r for r in storage if now-30*86400<=r['t']<=now and valid(r.get('charge')) and valid(r.get('discharge'))]
    return {'pv':diagnostics(pv),'night':{'recent':a,'prior':b,'recent_count':len(recent),'prior_count':len(prior),'warning':a is not None and b is not None and a>b*1.3 and a-b>.15},'battery':{'charge':sum(r['charge'] for r in pairs),'discharge':sum(r['discharge'] for r in pairs),'hours':len(pairs)}}
