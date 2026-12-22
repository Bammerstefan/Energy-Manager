"""Opt-in advisory notifications, with persistent per-day deduplication."""
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from math import isfinite
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_time_interval
from .simulation import simulate
from .tariffs import prices_for
from .tariff_manager import price_alerts
from .notification_rules import live_conditions, sustained, may_send, record_delivery, valid

FLAGS=('notify_low_pv','notify_low_soc','notify_cheap','notify_daily','notify_high_load','notify_surplus','notify_full_soc','notify_reserve_soc','notify_tomorrow','notify_load_anomaly','notify_tariff_low','notify_tariff_high')
def allowed(hour,start,end):
    return start==end or (start<=hour<end if start<end else hour>=start or hour<end)
def candidates(c,now,days,rows,load,report):
    day=now.date().isoformat(); tomorrow=(now.date()+timedelta(days=1)).isoformat(); out={}
    pv=days.get(tomorrow)
    if c['notify_low_pv'] and valid(pv) and pv<c['notify_pv_limit']:
        out['low_pv']=f'Morgen werden nur {pv:.1f} kWh PV-Ertrag erwartet.'
    if c.get('notify_tomorrow') and valid(pv) and now.hour>=c.get('notify_tomorrow_hour',18):
        out['tomorrow']=f'Morgen werden {pv:.1f} kWh PV-Ertrag erwartet (Prognose).';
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
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_notifications_'+entry.entry_id); self.sent={}; self.log=[]; self.cancel=None; self.busy=False; self.live_since={}; self.last_sample=None; self.delivery={}; self.error=None; self.retry_after=0; self.ready=[]; self.checked_at=None; self.stopped=False
    async def start(self):
        d=await self.store.async_load() or {}; self.sent=d.get('sent',{}); self.log=d.get('log',[]); self.delivery=d.get('delivery',{})
        if self.w.c['notify_enabled']: self.cancel=async_track_time_interval(self.hass,self.tick,timedelta(minutes=1))
    def stop(self):
        self.stopped=True
        if self.cancel: self.cancel(); self.cancel=None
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
        if self.stopped or not c['notify_enabled']: return
        ts=now.timestamp(); self.checked_at=now.isoformat()
        values={k:self.value(k,{'W':.001,'kW':1}) for k in ('load','pv','feed','grid','discharge')}
        values['soc']=self.value('soc',{'%':1})
        load=values['load']
        baseline=None
        if c.get('notify_load_anomaly') and not w.data.get('stale'):
            end=int(ts)//3600*3600+3600
            baseline=w.consumption.summary()['hourly'].get(str(end))
        conditions=live_conditions(c,values,baseline)
        ready=sustained(self.live_since,conditions,ts,self.last_sample,{'surplus':c.get('notify_surplus_minutes',10),'high_load':c['notify_load_minutes'],'load_anomaly':c['notify_load_minutes']})
        self.last_sample=ts; self.ready=sorted(ready)
        if not allowed(now.hour,c['notify_start'],c['notify_end']): return
        if ts<self.retry_after:return
        if not c['notify_service'].startswith('notify.'):
            self.error='Benachrichtigungsdienst nicht verfügbar';return
        service=c['notify_service'].removeprefix('notify.')
        if service=='send_message' or not self.hass.services.has_service('notify',service): self.error='Benachrichtigungsdienst nicht verfügbar'; return
        days={}; rows=[]
        if not w.data.get('stale') and getattr(w,'prediction',None):
            hours,days,_,_=w.prediction
            if c['notify_low_soc'] or c['notify_cheap']:
                rows=simulate(hours,w.consumption.summary()['hourly'],w.learning.summary()['factors'],c,self.value('soc',{'%':1}),now,prices_for(self.hass,c)).get('rows',[])
        vals=[]
        for k,label in [('yield_today','PV-Ertrag'),('load_today','Hausverbrauch'),('grid_today','Netzbezug'),('feed_today','Einspeisung')]:
            v=self.value(k,{'Wh':.001,'kWh':1}); vals.append(f'{label}: {v:.2f} kWh' if v is not None else f'{label}: keine Messung')
        report='Tageszwischenstand: '+ ' · '.join(vals)
        messages=candidates(c,now,days,rows,load if 'high_load' in ready else None,report)
        if c.get('notify_tariff_low') or c.get('notify_tariff_high'):
            messages.update(price_alerts(c,(prices_for(self.hass,c) or {}).get(int(ts)//3600*3600+3600)))
        if 'surplus' in ready:messages['surplus']=f"Seit mindestens {c.get('notify_surplus_minutes',10)} min PV-Überschuss; aktuell {values['feed']:.2f} kW Einspeisung. Momentaufnahme, keine Schaltfreigabe."
        if 'full_soc' in ready:messages['full_soc']=f"Akku-Ladestand {values['soc']:.0f} % (eingestellte Meldeschwelle erreicht)."
        if 'reserve_soc' in ready:messages['reserve_soc']=f"Akku-Ladestand {values['soc']:.0f} %; Mindestreserve {c['reserve']:.0f} % erreicht oder unterschritten."
        if 'load_anomaly' in ready:messages['load_anomaly']=f"Hausverbrauch seit mindestens {c['notify_load_minutes']} min über dem modellierten Vergleichswert: aktuell {load:.2f} kW, Stundenprofil {baseline:.2f} kWh/h."
        for key,msg in messages.items():
            if self.stopped:break
            if not may_send(key,day,ts,self.sent,self.delivery,c.get('notify_max_per_day',1),c.get('notify_repeat_minutes',120)):continue
            try:
                await self.hass.services.async_call('notify',service,{'title':'BamLabs Energy Manager','message':msg},blocking=True)
            except Exception:
                self.retry_after=ts+300
                raise
            record_delivery(key,day,ts,self.sent,self.delivery)
            self.log=(self.log+[{'time':now.isoformat(),'kind':key,'message':msg}])[-100:]
            await self.store.async_save({'sent':self.sent,'delivery':self.delivery,'log':self.log})
        self.error=None
    def summary(self): return {'enabled':self.w.c['notify_enabled'],'error':self.error,'log':self.log[-100:],'checked_at':self.checked_at,'ready':self.ready,'delivery':self.delivery}
