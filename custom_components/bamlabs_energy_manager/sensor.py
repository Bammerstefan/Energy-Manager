from datetime import timedelta
from math import isfinite
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN, DEFAULTS

SCAN_INTERVAL = timedelta(seconds=30)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([EnergySensor(entry, key, name, unit, cls) for key,name,unit,cls in [
        ('available','Nutzbare Speicherenergie','kWh',SensorDeviceClass.ENERGY),
        ('surplus','PV Überschuss rechnerisch','kW',SensorDeviceClass.POWER),
        ('heater_power','Heizung Volllast Schätzung','kW',SensorDeviceClass.POWER),
        ('forecast','Solarprognose heute','kWh',SensorDeviceClass.ENERGY),
        ('tomorrow','Solarprognose morgen','kWh',SensorDeviceClass.ENERGY),
        ('advice','Energieempfehlung',None,None),
        ('smart_today','Intelligente Solarprognose heute','kWh',SensorDeviceClass.ENERGY),
        ('smart_tomorrow','Intelligente Solarprognose morgen','kWh',SensorDeviceClass.ENERGY),
        ('smart_day_after','Intelligente Solarprognose übermorgen','kWh',SensorDeviceClass.ENERGY),
        ('smart_remaining','Intelligenter PV Restertrag heute','kWh',SensorDeviceClass.ENERGY),
        *[(f'bound_{h}_{b}',f'PV Prognose {label} {name}','kWh',SensorDeviceClass.ENERGY) for h,label in [(1,'morgen'),(2,'übermorgen')] for b,name in [('low','Untergrenze'),('high','Obergrenze')]],
    ]], True)

class EnergySensor(SensorEntity):
    _attr_has_entity_name = True
    def __init__(self, entry, key, name, unit, cls):
        self.entry = entry
        self.cfg = {**DEFAULTS, **entry.data, **entry.options}
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f'{entry.entry_id}_{key}'
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = cls
        if cls == SensorDeviceClass.POWER:
            self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN,entry.entry_id)},name='BamLabs Energy Manager',manufacturer='BamLabs',model='Energy Manager',sw_version='3.12.0')
    def number(self,key,unit=None):
        s=self.hass.states.get(self.cfg[key])
        if s is None: return None
        try: v=float(s.state)
        except (ValueError,TypeError): return None
        if not isfinite(v): return None
        if unit:
            actual=s.attributes.get('unit_of_measurement')
            if actual=='W' and unit=='kW': v/=1000
            elif actual=='Wh' and unit=='kWh': v/=1000
            elif actual!=unit: return None
        return v
    async def async_update(self):
        c=self.cfg; soc=self.number('soc','%'); pv=self.number('pv','kW'); load=self.number('load','kW')
        available=max(0,c['capacity']*(min(100,max(0,soc))-c['reserve'])/100) if soc is not None else None
        surplus=pv-load if pv is not None and load is not None else None
        h=self.hass.states.get(c['heater']); heater=c['heater_kw'] if h and h.state=='on' else 0 if h and h.state=='off' else None
        if self.key=='advice':
            v='Messwerte fehlen' if available is None or surplus is None else 'Speicherreserve beachten' if available<1 else 'PV-Überschuss prüfen' if surplus>1 else 'Verbrauch beobachten'
        elif self.key.startswith('bound_'):
            from datetime import datetime, timezone, timedelta
            from zoneinfo import ZoneInfo
            w=self.hass.data.get(DOMAIN,{}).get(self.entry.entry_id); v=None
            if w and getattr(w,'prediction',None) and not w.data.get('stale'):
                _,h,b=self.key.split('_'); now=datetime.now(timezone.utc); d=(now.astimezone(ZoneInfo(w.c['timezone'])).date()+timedelta(days=int(h))).isoformat()
                v=w.confidence.summary(w.prediction[1],now).get(d,{}).get(b)
        elif self.key.startswith('smart_'):
            from datetime import datetime, timedelta
            from zoneinfo import ZoneInfo
            w=self.hass.data.get(DOMAIN,{}).get(self.entry.entry_id)
            pred=getattr(w,'prediction',None)
            v=None
            if pred and not w.data.get('stale'):
                if self.key=='smart_remaining': v=pred[3]['remaining']
                else:
                    offset={'smart_today':0,'smart_tomorrow':1,'smart_day_after':2}[self.key]
                    d=(datetime.now(ZoneInfo(w.c['timezone']))+timedelta(days=offset)).date().isoformat()
                    v=pred[1].get(d)
        elif self.key in ('forecast','tomorrow'):
            from datetime import datetime, timedelta
            from zoneinfo import ZoneInfo
            w=self.hass.data.get(DOMAIN,{}).get(self.entry.entry_id)
            d=(datetime.now(ZoneInfo(w.c['timezone']))+timedelta(days=int(self.key=='tomorrow'))).date().isoformat() if w else ''
            v=w.data.get('days',{}).get(d) if w else None
            if v is None: v=self.number(self.key,'kWh')
        else: v={'available':available,'surplus':surplus,'heater_power':heater}[self.key]
        self._attr_available=v is not None
        self._attr_native_value=round(v,3) if isinstance(v,(int,float)) else v
