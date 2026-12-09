"""Opt-in live surplus control for explicitly dedicated switches only."""
from datetime import datetime, timezone, timedelta
from math import isfinite
from zoneinfo import ZoneInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
import asyncio

class Control:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.c=w.c; self.cancel=None; self.lock=asyncio.Lock()
        self.store=Store(hass,1,'bamlabs_control_'+entry.entry_id); self.log=[]; self.owned={}; self.paused=set(); self.seen={}
    async def start(self):
        data=await self.store.async_load() or {}; self.log=data.get('log',[])
        # Never resume ownership or switching after restart without explicit re-arm.
        self.armed=False
        self.cancel=async_track_time_interval(self.hass,self.tick,timedelta(minutes=1))
    async def stop(self):
        if self.cancel: self.cancel()
        async with self.lock: self.armed=False
    def power(self,key):
        s=self.hass.states.get(self.c.get(key,''))
        if not s or (datetime.now(timezone.utc)-s.last_reported).total_seconds()>180: return None
        try: v=float(s.state)
        except (ValueError,TypeError): return None
        u=s.attributes.get('unit_of_measurement'); return (v/1000 if u=='W' else v) if isfinite(v) and v>=0 and u in ('W','kW') else None
    def soc(self):
        s=self.hass.states.get(self.c.get('soc',''))
        if not s or (datetime.now(timezone.utc)-s.last_reported).total_seconds()>180: return None
        try: v=float(s.state)
        except (ValueError,TypeError): return None
        return v if isfinite(v) and 0<=v<=100 else None
    async def record(self,e,action,reason):
        self.log=(self.log+[dict(time=datetime.now(timezone.utc).isoformat(),entity=e,action=action,reason=reason)])[-200:]
        await self.store.async_save({'log':self.log})
    def status(self): return dict(armed=self.armed,owned=list(self.owned),paused=list(self.paused),log=self.log[-30:])
    async def arm(self,enabled):
        async with self.lock:
            self.armed=enabled; self.seen.clear()
            if enabled and not self.owned: self.paused.clear()
            await self.record('', 'Freigabe' if enabled else 'Pause','Manuell; laufende Geräte bleiben unverändert')
            if not enabled: self.owned.clear()
    async def tick(self,now):
        async with self.lock:
            if not self.armed: return
            pv=self.power('pv'); load=self.power('load'); feed=self.power('feed'); soc=self.soc(); grid=self.power('grid')
            hour=now.astimezone(ZoneInfo(self.c['timezone'])).hour
            valid=all(v is not None for v in (pv,load,feed,grid)) and (not self.c['capacity'] or soc is not None)
            for x in sorted(self.c['consumers'],key=lambda x:x.get('priority',50)):
                e=x['entity']; s=self.hass.states.get(e)
                if not x.get('automatic') or not x.get('flexible') or not e.startswith('switch.') or e==self.c.get('heater') or e in self.paused: continue
                if not s or s.state not in ('on','off'): self.seen.pop(e,None); continue
                if e in self.owned:
                    if s.state!='on':
                        self.owned.pop(e); self.paused.add(e); await self.record(e,'Pause','Manuelle Änderung erkannt'); continue
                    elapsed=(now.timestamp()-self.owned[e])/60
                    reserve_ok=not self.c['capacity'] or (soc is not None and soc>=max(self.c['reserve'],x['min_soc']))
                    if not valid or not reserve_ok or not x['start_hour']<=hour<x['end_hour'] or elapsed>=x.get('max_minutes',120) or (elapsed>=x['minutes'] and grid>0.2):
                        await self.switch(e,False,'Laufzeit beendet / Reserve / Netzbezug / Zeitfenster'); self.owned.pop(e,None); self.paused.add(e); return
                    continue
                if s.state!='off': self.seen.pop(e,None); continue
                ok=valid and x['kw']>0 and grid<=0.1 and min(feed,pv-load)>=x['kw']+0.3 and (not self.c['capacity'] or soc>=max(self.c['reserve'],x['min_soc'])) and x['start_hour']<=hour<x['end_hour'] and hour*60+now.astimezone(ZoneInfo(self.c['timezone'])).minute+x['minutes']<=x['end_hour']*60
                if not ok: self.seen.pop(e,None); continue
                self.seen[e]=self.seen.get(e,0)+1
                if self.seen[e]>=3:
                    if await self.switch(e,True,'Drei Messungen mit PV-Überschuss'): self.owned[e]=now.timestamp()
                    self.seen.clear(); return
    async def switch(self,e,on,reason):
        try:
            await self.hass.services.async_call('switch','turn_on' if on else 'turn_off',{'entity_id':e},blocking=True)
            await self.record(e,'Ein' if on else 'Aus',reason); return True
        except Exception as exc:
            self.paused.add(e); await self.record(e,'Fehler',str(exc)); return False
