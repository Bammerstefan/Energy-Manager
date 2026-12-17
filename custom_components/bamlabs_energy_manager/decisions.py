"""Prospective hourly decision audit; never actuates devices."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from math import isfinite
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_utc_time_change
from .energy_plan import energy_plan
from .tariffs import prices_for

def number(v): return isinstance(v,(int,float)) and isfinite(v)

def summarize(plans,pv,load,history,zone,now):
    maps=[{r['t']:r for r in rows} for rows in (pv,load,history)]
    days={}; tz=ZoneInfo(zone)
    for r in plans:
        t=r['t']
        if t+3600>now.timestamp(): continue
        d=datetime.fromtimestamp(t,tz).date().isoformat()
        b=days.setdefault(d,dict(day=d,hours=0,matched=0,pv_error=0,load_error=0,cost_hours=0,actual_cost=0,planned_cost=0,baseline_cost=0,sim_hours=0,sim_difference=0))
        b['hours']+=1
        p,l,h=[m.get(t,{}) for m in maps]
        if number(p.get('a')) and number(l.get('a')):
            b['matched']+=1; b['pv_error']+=abs(p['a']-r['pv']); b['load_error']+=abs(l['a']-r['load'])
        if number(h.get('cost')) and number(h.get('revenue')):
            b['cost_hours']+=1; b['actual_cost']+=h['cost']-h['revenue']; b['planned_cost']+=r['cost']; b['baseline_cost']+=r['baseline']
        if number(r.get('sim_difference')):
            b['sim_hours']+=1; b['sim_difference']+=r['sim_difference']
    return sorted(days.values(),key=lambda x:x['day'],reverse=True)[:90]

class Decisions:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_decisions_'+entry.entry_id); self.rows=[]; self.cancel=None
    async def start(self):
        self.rows=(await self.store.async_load() or {}).get('rows',[])
        if self.w.c['decision_learning'] or self.w.c['daily_decision_report'] or self.w.c['savings_analysis']:
            self.cancel=async_track_utc_time_change(self.hass,self.tick,minute=55,second=0)
    def stop(self):
        if self.cancel: self.cancel()
    async def tick(self,now):
        w=self.w; c=w.c
        if w.data.get('stale') or not getattr(w,'prediction',None): return
        hours,days,_,_=w.prediction
        try: soc=float(self.hass.states.get(c['soc']).state)
        except (ValueError,TypeError,AttributeError): soc=None
        strategy=await self.hass.async_add_executor_job(energy_plan,hours,w.consumption.summary()['hourly'],w.learning.summary()['factors'],c,soc,now,prices_for(self.hass,c),w.confidence.summary(days,now),w.heating.summary())
        base=strategy['scenarios']['self_use']['rows']; storage=strategy['storage']; chosen=storage.get('optimized',{}).get('rows') or storage.get('pv_only',{}).get('rows') or []
        if not base: return
        b=base[0]; t=b['t']-3600
        if t<=now.timestamp() or any(r['t']==t for r in self.rows): return
        r=chosen[0] if chosen and chosen[0]['t']==b['t'] else b
        baseline=max(0,b['load']-b['pv'])*b['price']-max(0,b['pv']-b['load'])*c['feed_price']
        row=dict(t=t,pv=b['pv'],load=b['load'],cost=r['cost'],baseline=baseline,reason=r.get('reason','Eigenverbrauch'),issued=int(now.timestamp()))
        # Only compare complete scenarios with equal terminal SOC; include wear.
        opt=storage.get('optimized',{}); ref=storage.get('pv_only',{})
        if opt.get('rows') and ref.get('rows') and len(opt['rows'])==len(ref['rows']) and abs(opt['end_soc']-ref['end_soc'])<0.01:
            row['sim_difference']=ref['rows'][0]['cost']+ref['rows'][0]['wear']-opt['rows'][0]['cost']-opt['rows'][0]['wear']
        self.rows=(self.rows+[row])[-17520:]; await self.store.async_save({'rows':self.rows})
    def summary(self):
        c=self.w.c
        if not any(c[k] for k in ('decision_learning','daily_decision_report','savings_analysis')): return {}
        return {'days':summarize(self.rows,self.w.learning.data.get('rows',[]),self.w.consumption.data.get('rows',[]),self.w.history.rows,c['timezone'],datetime.now(timezone.utc)), 'recent':self.rows[-24:], 'count':len(self.rows)}
