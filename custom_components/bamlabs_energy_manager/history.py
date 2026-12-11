"""Hourly sampled energy estimates; missing intervals are not zero."""
from math import isfinite
from .tariffs import prices_for
from homeassistant.helpers.storage import Store
from homeassistant.helpers.event import async_track_utc_time_change

class EnergyHistory:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_history_'+entry.entry_id); self.rows=[]; self.pending={}; self.cancel=None
    async def start(self):
        data=await self.store.async_load() or {}; self.rows=data.get('rows',[])
        self.cancel=async_track_utc_time_change(self.hass,self.tick,minute=0,second=10)
    def stop(self):
        if self.cancel: self.cancel()
    def value(self,key):
        s=self.hass.states.get(self.w.c.get(key,''))
        if not s: return None
        try:
            v=float(s.state); u=s.attributes.get('unit_of_measurement')
            if not isfinite(v) or v<0: return None
            if key=='soc': return v if u=='%' and v<=100 else None
            return v/1000 if u=='W' else v if u=='kW' else None
        except (ValueError,TypeError): return None
    async def tick(self,now):
        t=int(now.timestamp())//3600*3600
        row={'t':t-3600}
        # Instantaneous power is deliberately not treated as hourly energy.
        for key in ('grid','feed','charge','discharge'):
            entity=self.w.c.get(key+'_total',''); s=self.hass.states.get(entity) if entity else None
            try:
                v=float(s.state); u=s.attributes.get('unit_of_measurement'); v=v/1000 if u=='Wh' else v if u=='kWh' else None
                if v is None or not isfinite(v) or v<0: continue
            except (AttributeError,ValueError,TypeError): continue
            old=self.pending.get(key)
            if old and old[0]==t-3600 and old[1]==entity and v>=old[2]: row[key]=round(v-old[2],3)
            self.pending[key]=(t,entity,v)
        prices=prices_for(self.hass,self.w.c)
        price=self.w.c.get('price') if prices is None else prices.get(t)
        if 'grid' in row and isinstance(price,(int,float)) and isfinite(price): row['cost']=round(row['grid']*price,5)
        feed_price=self.w.c.get('feed_price')
        if 'feed' in row and isinstance(feed_price,(int,float)) and isfinite(feed_price): row['revenue']=round(row['feed']*feed_price,5)
        soc=self.value('soc')
        if soc is not None: row['soc']=soc
        if len(row)>1:
            self.rows=[r for r in self.rows if r['t']!=row['t']]+[row]; self.rows=self.rows[-17520:]
            await self.store.async_save({'rows':self.rows})
