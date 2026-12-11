"""Measured heating energy and conservative temperature-based estimates."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from math import isfinite
from statistics import mean
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_utc_time_change

class Heating:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_heating_'+entry.entry_id); self.rows=[]; self.pending=None; self.cancel=None
    async def start(self):
        data=await self.store.async_load() or {}
        if data.get('source')==self.w.c['heater_total']: self.rows=data.get('rows',[])
        self.cancel=async_track_utc_time_change(self.hass,self.tick,minute=0,second=15)
    def stop(self):
        if self.cancel: self.cancel()
    def read(self,key,units):
        s=self.hass.states.get(self.w.c.get(key,''))
        try:
            v=float(s.state); u=s.attributes.get('unit_of_measurement')
            return v*units[u] if isfinite(v) and u in units else None
        except (AttributeError,ValueError,TypeError): return None
    async def tick(self,now):
        t=int(now.timestamp())//3600*3600; v=self.read('heater_total',{'Wh':.001,'kWh':1}); temp=self.read('outdoor',{'°C':1}); old=self.pending
        if old and old['t']==t-3600 and v is not None and v>=old['v']>=0:
            row={'t':old['t'],'a':round(v-old['v'],3),'temp':old['temp']}
            self.rows=([r for r in self.rows if r['t']!=row['t']]+[row])[-17520:]
            await self.store.async_save({'source':self.w.c['heater_total'],'rows':self.rows})
        self.pending={'t':t,'v':v,'temp':temp} if v is not None and v>=0 else None
    def summary(self):
        c=self.w.c; tz=ZoneInfo(c['timezone']); now=datetime.now(timezone.utc); today=now.astimezone(tz).date(); days={}; groups={}
        for r in self.rows:
            d=datetime.fromtimestamp(r['t'],tz).date().isoformat(); b=days.setdefault(d,{'energy':0,'hours':0}); b['energy']+=r['a']; b['hours']+=1
            if r.get('temp') is not None: groups.setdefault(int(r['temp']//5)*5,[]).append(r['a'])
        forecast={}
        if not self.w.data.get('stale'):
            for ts,h in self.w.data.get('hours',{}).items():
                start=int(ts)-3600; temp=h.get('temp')
                if start<now.timestamp() or temp is None: continue
                g=groups.get(int(temp//5)*5,[])
                if len(g)<5: continue
                d=datetime.fromtimestamp(start,tz).date().isoformat(); b=forecast.setdefault(d,{'energy':0,'hours':0}); b['energy']+=mean(g[-200:]); b['hours']+=1
        return {'count':len(self.rows),'days':days,'forecast':forecast,'groups':[{'temp':k,'energy':mean(v),'count':len(v)} for k,v in sorted(groups.items())], 'today':days.get(today.isoformat()),'source':c['heater_total']}
