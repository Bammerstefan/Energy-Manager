"""Daily issued forecasts, verified only against complete hourly meter records."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from math import isfinite
from statistics import median
from homeassistant.helpers.storage import Store

class Confidence:
    def __init__(self,hass,entry,w):
        self.w=w; self.store=Store(hass,1,'bamlabs_confidence_'+entry.entry_id); self.data={}
    async def start(self):
        self.data=await self.store.async_load() or {}
        if self.data.get('signature')!=self.w.learning.signature:
            self.data={'signature':self.w.learning.signature,'issued':{},'verified':[]}
    async def update(self,days,now):
        tz=ZoneInfo(self.w.c['timezone']); today=now.astimezone(tz).date(); issued=self.data['issued']; verified=self.data['verified']; changed=False
        rows={r['t']:r['a'] for r in self.w.learning.data.get('rows',[]) if isinstance(r.get('a'),(int,float)) and isfinite(r['a']) and r['a']>=0}
        for key,v in list(issued.items()):
            d=datetime.fromisoformat(v['day']).date()
            if d>=today: continue
            start=int(datetime.combine(d,datetime.min.time(),tz).timestamp()); end=int(datetime.combine(d+timedelta(days=1),datetime.min.time(),tz).timestamp()); stamps=list(range(start,end,3600))
            if all(t in rows for t in stamps):
                verified.append({**v,'actual':round(sum(rows[t] for t in stamps),3)}); del issued[key]; changed=True
            elif (today-d).days>3: del issued[key]; changed=True
        # First available forecast between 04:00 and 05:00 local, fixed for each horizon.
        if now.astimezone(tz).hour==4 and not self.w.data.get('stale'):
            for h in range(3):
                d=(today+timedelta(days=h)).isoformat(); key=f'{d}/{h}'
                if key not in issued and d in days and isinstance(days[d],(int,float)) and isfinite(days[d]):
                    issued[key]={'day':d,'horizon':h,'forecast':days[d],'issued':now.isoformat()}; changed=True
        self.data['verified']=verified[-2190:]
        if changed: await self.store.async_save(self.data)
    def summary(self,days,now):
        today=now.astimezone(ZoneInfo(self.w.c['timezone'])).date(); result={}
        for h in range(3):
            d=(today+timedelta(days=h)).isoformat(); p=days.get(d); rows=[r for r in self.data['verified'] if r['horizon']==h][-180:]; errors=sorted(r['actual']-r['forecast'] for r in rows); n=len(errors)
            # Empirical central 80% error range, not a calibrated probability guarantee.
            lo=hi=None
            if n>=20 and p is not None and h>0:
                lo=round(max(0,min(p,p+errors[int(.1*(n-1))])),2); hi=round(max(p,p+errors[int(.9*(n-1))]),2)
            result[d]={'horizon':h,'forecast':p,'low':lo,'high':hi,'count':n,'mae':round(sum(abs(e) for e in errors)/n,2) if n else None,'bias':round(-sum(errors)/n,2) if n else None}
        return result

def patterns(rows,tz):
    groups={}; recent=[]
    for r in rows[-4000:]:
        p=r.get('p',0); a=r.get('a'); cloud=r.get('cloud')
        if p<.5 or not isinstance(a,(int,float)) or not isfinite(a) or not isinstance(cloud,(int,float)) or cloud>=25:continue
        hour=datetime.fromtimestamp(r['t'],ZoneInfo(tz)).hour; groups.setdefault(hour,[]).append(a/p)
        recent.append((r['t'],a/p))
    return [{'hour':h,'samples':len(v),'ratio':round(median(v),3),'repeated_low':sum(x<.6 for x in v)} for h,v in sorted(groups.items()) if len(v)>=10 and sum(x<.6 for x in v)>=.6*len(v)]
