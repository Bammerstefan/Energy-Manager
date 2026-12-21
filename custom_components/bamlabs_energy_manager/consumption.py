"""Local hourly consumption profiles, independent of PV training."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from math import isfinite
from homeassistant.helpers.storage import Store
from homeassistant.helpers.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.helpers.event import async_track_utc_time_change

class Consumption:
    def __init__(self,hass,entry,w):
        self.hass=hass; self.w=w; self.store=Store(hass,1,'bamlabs_consumption_'+entry.entry_id); self.data={}; self.cancel=None
    async def start(self):
        self.data=await self.store.async_load() or {}
        if self.data.get('source')!=self.w.c['load_total']:
            self.data={'source':self.w.c['load_total'],'rows':[],'pending':None}
        # Backfill hourly consumption from Home Assistant long-term statistics.
        # This lets the forecast use existing recorder history immediately,
        # instead of waiting several days for this integration to learn from scratch.
        await self._import_statistics()
        self.cancel=async_track_utc_time_change(self.hass,self.tick,minute=0,second=5)

    async def _import_statistics(self):
        entity=self.w.c.get('load_total')
        if not entity:
            return
        state=self.hass.states.get(entity)
        unit=state.attributes.get('unit_of_measurement') if state else None
        if unit not in ('Wh','kWh'):
            return
        start=datetime.now(timezone.utc)-timedelta(days=35)
        end=datetime.now(timezone.utc)
        try:
            stats=await get_instance(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass,
                start,
                end,
                {entity},
                'hour',
                None,
                {'change'},
            )
        except (ImportError, RuntimeError, ValueError, TypeError):
            return
        state=self.hass.states.get(entity)
        if not state or state.attributes.get('unit_of_measurement')!=unit:
            return
        historical=stats.get(entity,[]) if isinstance(stats,dict) else []
        by_time={int(row['t']):row for row in self.data.get('rows',[]) if isinstance(row,dict) and 't' in row}
        current_hour=int(datetime.now(timezone.utc).timestamp())//3600*3600
        for item in historical:
            stamp=item.get('start')
            amount=item.get('change')
            if stamp is None or amount is None:
                continue
            try:
                # Recorder returns `start` as a datetime on current HA releases;
                # older releases may expose a numeric timestamp.
                if hasattr(stamp, "timestamp"):
                    stamp=int(stamp.timestamp())
                else:
                    stamp=float(stamp)
                    # Home Assistant recorder statistics can expose Unix
                    # timestamps in milliseconds; Store uses seconds.
                    if stamp > 100_000_000_000:
                        stamp /= 1000
                    stamp=int(stamp)
                amount=float(amount)/(1000 if unit=='Wh' else 1)
            except (TypeError,ValueError,OverflowError,OSError):
                continue
            if stamp>=current_hour or amount<0 or not isfinite(amount):
                continue
            # Convert the recorder counter's unit to canonical kWh.
            by_time[stamp]={'t':stamp,'a':round(amount,3),'temp':None,'unit':'kWh'}
        self.data['rows']=sorted(by_time.values(),key=lambda row:row['t'])[-17520:]
        await self.store.async_save(self.data)
    def stop(self):
        if self.cancel: self.cancel()
    def total(self):
        s=self.hass.states.get(self.w.c['load_total'])
        if s is None: return None
        try:
            v=float(s.state); u=s.attributes.get('unit_of_measurement')
            return v/(1000 if u=='Wh' else 1) if u in ('Wh','kWh') and isfinite(v) and v>=0 else None
        except (ValueError,TypeError): return None
    async def tick(self,now):
        t=int(now.timestamp())//3600*3600; v=self.total(); old=self.data.get('pending'); rows=self.data['rows']
        if old and old['t']==t-3600 and v is not None and v>=old['v']:
            rows.append({'t':old['t'],'a':round(v-old['v'],3),'temp':old.get('temp'),'unit':'kWh'})
        self.data['rows']=rows[-17520:]
        self.data['pending']={'t':t,'v':v,'temp':self.w.data.get('hours',{}).get(str(t+3600),{}).get('temp')} if v is not None else None
        await self.store.async_save(self.data)
    def summary(self):
        rows=self.data.get('rows',[]); tz=ZoneInfo(self.w.c['timezone']); days={}; coverage={}; hourly={}
        groups={}
        for r in rows:
            d=datetime.fromtimestamp(r['t'],tz); groups.setdefault((d.hour,d.weekday()>=5),[]).append(r)
        now=datetime.now(tz)
        for ts,h in self.w.data.get('hours',{}).items():
            d=datetime.fromtimestamp(int(ts)-3600,tz); key=d.date().isoformat()
            if d.date()<now.date(): continue
            g=groups.get((d.hour,d.weekday()>=5),[])
            if len(g)<3: continue
            temp=h.get('temp'); close=[r for r in g if temp is not None and r['temp'] is not None and abs(r['temp']-temp)<=5]
            g=(close if len(close)>=3 else g)[-30:]
            hourly[ts]=sum(r['a'] for r in g)/len(g); days[key]=days.get(key,0)+hourly[ts]; coverage[key]=coverage.get(key,0)+1
        return {'hourly':hourly,'count':len(rows),'last':rows[-1] if rows else None,'days':{k:round(v,2) for k,v in days.items()},'coverage':coverage,'recent':rows[-24:]}
