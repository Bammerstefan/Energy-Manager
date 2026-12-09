from datetime import timedelta
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
import logging
_LOG=logging.getLogger(__name__)
class Weather:
    def __init__(self,hass,entry,c):
        self.hass=hass; self.c=c; self.data={}; self.cancel=None; self.store=Store(hass,1,'bamlabs_energy_manager_'+entry.entry_id)
    async def start(self):
        self.data=await self.store.async_load() or {}
        self.cancel=async_track_time_interval(self.hass,self.refresh,timedelta(hours=1))
        self.hass.async_create_task(self.refresh())
    def stop(self):
        if self.cancel: self.cancel()
    async def refresh(self,now=None):
        c=self.c
        if not c['planes']: return
        try:
            import asyncio
            from datetime import datetime,timezone
            days={}; weather={}
            async with asyncio.timeout(45):
                for plane in c['planes']:
                    params={'latitude':c['latitude'],'longitude':c['longitude'],'timezone':c['timezone'],'forecast_days':7,'hourly':'global_tilted_irradiance,temperature_2m,cloud_cover,visibility,sunshine_duration','tilt':plane['tilt'],'azimuth':plane['azimuth']}
                    async with async_get_clientsession(self.hass).get('https://api.open-meteo.com/v1/forecast',params=params) as resp:
                        resp.raise_for_status(); h=(await resp.json())['hourly']
                    for t,v in zip(h['time'],h['global_tilted_irradiance']):
                        if v is None: raise ValueError('Missing irradiance')
                        from datetime import datetime as dt
                        d=(dt.fromisoformat(t)-timedelta(seconds=1)).date().isoformat()
                        days[d]=days.get(d,0)+v*plane['kwp']*c['efficiency']/1000
                    weather=h
            # Exclude incomplete boundary days (midnight is preceding hour).
            dates=sorted(days)[1:-1]
            self.data={'days':{d:round(days[d],2) for d in dates},'updated':datetime.now(timezone.utc).isoformat(),'stale':False,'weather':weather}
            await self.store.async_save(self.data)
        except Exception as exc:
            self.data={**self.data,'stale':True}; _LOG.warning('Weather update failed: %s',exc)
