"""Opt-in advisory notifications, with persistent per-day deduplication."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from math import isfinite
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval
from .simulation import simulate
from .tariffs import prices_for

FLAGS=('notify_low_pv','notify_low_soc','notify_cheap','notify_daily','notify_high_load')
def allowed(hour,start,end):
    return start==end or (start<=hour<end if start<end else hour>=start or hour<end)
def candidates(c,now,days,rows,load,report):
    day=now.date().isoformat(); tomorrow=(now.date()+timedelta(days=1)).isoformat(); out={}
    pv=days.get(tomorrow)
    if c['notify_low_pv'] and pv is not None and pv<c['notify_pv_limit']:
        out['low_pv']=f'Morgen werden nur {pv:.1f} kWh PV-Ertrag erwartet.'
    near=[r for r in rows if 0<r['t']-now.timestamp()<=24*3600]
    low=next((r for r in near if r.get('soc') is not None and r['soc']<=c['notify_soc_limit']),None)
    if c['notify_low_soc'] and low:
        out['low_soc']=f"Speicherprognose: {low['soc']:.0f} % bis {datetime.fromtimestamp(low['t'],now.tzinfo):%d.%m. %H:%M}."
    cheap=[r for r in near if r['price']<=c['notify_price_limit']]
    if c['notify_cheap'] and c['dynamic_tariff'] and cheap:
        r=min(cheap,key=lambda x:x['price']); out['cheap']=f"Günstige Verbrauchszeit: {datetime.fromtimestamp(r['t']-3600,now.tzinfo):%d.%m. %H:%M}, {r['price']:.3f} EUR/kWh."
    if c['notify_high_load'] and load is not None and load>=c['notify_load_limit']:
        out['high_load']=f'Anhaltend hoher Hausverbrauch: {load:.1f} kW.'
    if c['notify_daily'] and now.hour>=c['notify_report_hour']:
        out['daily']=report
    return out

class Notifications:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_notifications_'+entry.entry_id); self.sent={}; self.log=[]; self.cancel=None; self.busy=False; self.high_since=None; self.error=None
    async def start(self):
        d=await self.store.async_load() or {}; self.sent=d.get('sent',{}); self.log=d.get('log',[])
        if self.w.c['notify_enabled']: self.cancel=async_track_time_interval(self.hass,self.tick,timedelta(minutes=1))
    def stop(self):
        if self.cancel: self.cancel()
    def value(self,key,units):
        s=self.hass.states.get(self.w.c.get(key,''))
        try:
            v=float(s.state); u=s.attributes.get('unit_of_measurement'); return v*units[u] if isfinite(v) and v>=0 else None
        except (AttributeError,ValueError,TypeError,KeyError): return None
    async def tick(self,_):
        if self.busy: return
        self.busy=True
        try: await self.check()
        except Exception as e: self.error=str(e)[:200]
        finally: self.busy=False
    async def check(self):
        w=self.w; c=w.c; now=datetime.now(ZoneInfo(c['timezone'])); day=now.date().isoformat()
        if not c['notify_enabled']: return
        load=self.value('load',{'W':.001,'kW':1}); ts=now.timestamp()
        if load is None or load<c['notify_load_limit']: self.high_since=None
        elif self.high_since is None: self.high_since=ts
        if not allowed(now.hour,c['notify_start'],c['notify_end']): return
        service=c['notify_service'].removeprefix('notify.')
        if not self.hass.services.has_service('notify',service): self.error='Benachrichtigungsdienst nicht verfügbar'; return
        days={}; rows=[]
        if not w.data.get('stale') and getattr(w,'prediction',None):
            hours,days,_,_=w.prediction
            if c['notify_low_soc'] or c['notify_cheap']:
                rows=simulate(hours,w.consumption.summary()['hourly'],w.learning.summary()['factors'],c,self.value('soc',{'%':1}),now,prices_for(self.hass,c)).get('rows',[])
        vals=[]
        for k,label in [('yield_today','PV-Ertrag'),('load_today','Hausverbrauch'),('grid_today','Netzbezug'),('feed_today','Einspeisung')]:
            v=self.value(k,{'Wh':.001,'kWh':1}); vals.append(f'{label}: {v:.2f} kWh' if v is not None else f'{label}: keine Messung')
        report='Tageszwischenstand: '+ ' · '.join(vals)
        for key,msg in candidates(c,now,days,rows,load if self.high_since is not None and ts-self.high_since>=c['notify_load_minutes']*60 else None,report).items():
            if self.sent.get(key)==day: continue
            await self.hass.services.async_call('notify',service,{'title':'BamLabs Energy Manager','message':msg},blocking=True)
            self.sent[key]=day; self.log=(self.log+[{'time':now.isoformat(),'kind':key,'message':msg}])[-100:]
            await self.store.async_save({'sent':self.sent,'log':self.log})
        self.error=None
    def summary(self): return {'enabled':self.w.c['notify_enabled'],'error':self.error,'log':self.log[-20:]}
