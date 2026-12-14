"""Local hourly forecast verification; no device control."""
from datetime import datetime, timezone
from math import isfinite
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_utc_time_change
import json
from .smart import Smart

class Learning:
    def __init__(self,hass,entry,weather):
        self.hass=hass; self.w=weather; self.store=Store(hass,1,'bamlabs_learning_'+entry.entry_id); self.data={}; self.cancel=None
        self.signature=json.dumps([weather.c[k] for k in ('latitude','longitude','timezone','planes','efficiency','yield_total')],sort_keys=True)
    async def start(self):
        self.data=await self.store.async_load() or {}
        if self.data.get('signature')!=self.signature:
            self.data={'signature':self.signature,'rows':[],'pending':None,'factors':{}}
        self.cancel=async_track_utc_time_change(self.hass,self.tick,minute=0,second=0)
    def stop(self):
        if self.cancel: self.cancel()
    def total(self):
        s=self.hass.states.get(self.w.c['yield_total'])
        if not s: return None
        try:
            v=float(s.state); u=s.attributes.get('unit_of_measurement')
            return v/(1000 if u=='Wh' else 1) if u in ('Wh','kWh') and isfinite(v) and v>=0 else None
        except (ValueError,TypeError): return None
    async def tick(self,now):
        t=int(now.timestamp())//3600*3600; total=self.total(); old=self.data.get('pending'); rows=self.data['rows']; factors=self.data['factors']
        if old and old['t']==t-3600 and total is not None and total>=old['total']:
            a=round(total-old['total'],3); p=old['p']; k=old['class']; row={**old,'a':a,'error':round(a-p,3)}; rows.append(row)
            if p>=0.2:
                f,n=factors.get(k,[1,0]); ratio=max(0.05,min(2.5,a/p)); factors[k]=[round(f+(ratio-f)/(min(n,19)+1),4),n+1]
        self.data['rows']=rows[-17520:]
        h=self.w.data.get('hours',{}).get(str(t+3600)); self.data['pending']=None
        if total is not None and h and not self.w.data.get('stale'):
            self.data['pending']={**h,**Smart(self.data['rows'],self.w.c['timezone'],self.w.c['latitude'],self.w.c['longitude']).predict(h,t),'t':t,'total':total,'issued':self.w.data.get('updated')}
        await self.store.async_save(self.data)
    def summary(self):
        rows=self.data.get('rows',[]); valid=[r for r in rows if r['p']>=0.2]; return {'count':len(rows),'trained':len(valid),'factors':self.data.get('factors',{}),'last':rows[-1] if rows else None,'mae':round(sum(abs(r['error']) for r in valid)/len(valid),3) if valid else None,'recent':rows[-24:]}
