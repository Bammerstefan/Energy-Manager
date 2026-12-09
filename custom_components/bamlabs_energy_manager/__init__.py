from pathlib import Path
import voluptuous as vol
from .const import ENTITY_KEYS
from .weather import Weather
from .learning import Learning
from .consumption import Consumption
from .simulation import simulate
from datetime import datetime, timezone
from homeassistant.helpers import storage
from homeassistant.const import Platform
from homeassistant.components import panel_custom, frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback
from .const import DOMAIN, DEFAULTS

PANEL = 'bamlabs-energy-manager'

@websocket_api.websocket_command({'type': 'bamlabs_energy_manager/config'})
@websocket_api.require_admin
@callback
def ws_config(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    connection.send_result(msg['id'], config_for(hass, entries[0]) if entries else DEFAULTS)

def config_for(hass, entry):
    c={**DEFAULTS, **entry.data, **entry.options}
    for k in ('latitude','longitude','timezone'):
        if c[k] is None or c[k]=='': c[k]=getattr(hass.config, 'time_zone' if k=='timezone' else k)
    if 'legacy' not in entry.options and str(entry.data.get('pv','')).startswith('sensor.foxess_modbus_wechselrichter_pv_power_wechselrichter'):
        c.update(legacy=True)
        if not c['planes']: c['planes']=[{'kwp':5,'azimuth':-90,'tilt':30},{'kwp':10,'azimuth':0,'tilt':30},{'kwp':5,'azimuth':90,'tilt':30}]
    return c

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/save','config':dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save(hass, connection, msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    if not entries: return connection.send_error(msg['id'],'not_found','Integration fehlt')
    try:
        c=msg['config']; out={}
        for k in ENTITY_KEYS:
            v=c.get(k,'')
            if not isinstance(v,str) or (v and hass.states.get(v) is None): raise ValueError('Ungültige Entität: '+k)
            out[k]=v
        for k,lo,hi in [('latitude',-90,90),('longitude',-180,180),('capacity',0,100000),('reserve',0,100),('heater_kw',0,10000),('efficiency',0.01,1),('price',-10,100),('feed_price',-10,100),('battery_power',0,100000),('battery_efficiency',0.01,1)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c[k])
        from zoneinfo import ZoneInfo
        ZoneInfo(c['timezone']); out['timezone']=c['timezone']
        out['planes']=vol.Schema([{'kwp':vol.All(vol.Coerce(float),vol.Range(min=0,max=100000)),'azimuth':vol.All(vol.Coerce(float),vol.Range(min=-180,max=180)),'tilt':vol.All(vol.Coerce(float),vol.Range(min=0,max=90))}])(c['planes'])
        out['consumers']=vol.Schema([{'name':str,'entity':str}])(c.get('consumers',[]))
        for x in out['consumers']:
            if not hass.states.get(x['entity']): raise ValueError('Verbraucher fehlt')
        for k in ('brand','heater_type'): out[k]=str(c.get(k,''))[:100]
        out['legacy']=bool(c.get('legacy',False))
    except (ValueError,TypeError,KeyError,vol.Invalid) as err: return connection.send_error(msg['id'],'invalid_config',str(err))
    entry=entries[0]; hass.config_entries.async_update_entry(entry,options=out)
    await hass.config_entries.async_reload(entry.entry_id)
    connection.send_result(msg['id'],config_for(hass,entry))

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/weather'})
@websocket_api.require_admin
@callback
def ws_weather(hass,connection,msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w: return connection.send_result(msg['id'],{})
    l=w.learning.summary(); c=w.consumption.summary(); state=hass.states.get(w.c['soc'])
    try: soc=float(state.state) if state else None
    except (ValueError,TypeError): soc=None
    sim={'reason':'Wetterdaten veraltet'} if w.data.get('stale') else simulate(w.data.get('hours',{}),c['hourly'],l['factors'],w.c,soc,datetime.now(timezone.utc))
    connection.send_result(msg['id'],{**w.data,'learning':l,'consumption':c,'simulation':sim})

async def async_setup(hass, config):
    await hass.http.async_register_static_paths([StaticPathConfig('/bamlabs_energy_manager_static', str(Path(__file__).parent / 'frontend'), False)])
    websocket_api.async_register_command(hass, ws_config)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_weather)
    return True

async def async_setup_entry(hass, entry):
    w=Weather(hass,entry,config_for(hass,entry))
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=w
    await w.start()
    w.learning=Learning(hass,entry,w)
    await w.learning.start()
    w.consumption=Consumption(hass,entry,w)
    await w.consumption.start()
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    await panel_custom.async_register_panel(hass, webcomponent_name='bamlabs-energy-manager-panel', frontend_url_path=PANEL, sidebar_title='BamLabs Energy Manager', sidebar_icon='mdi:home-lightning-bolt', module_url='/bamlabs_energy_manager_static/panel.js?v=0.6.0', require_admin=True)
    return True

async def async_unload_entry(hass, entry):
    ok = await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
    if ok:
        w=hass.data[DOMAIN].pop(entry.entry_id)
        w.learning.stop()
        w.consumption.stop()
        w.stop()
        frontend.async_remove_panel(hass, PANEL, warn_if_unknown=True)
    return ok
