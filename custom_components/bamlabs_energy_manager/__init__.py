from pathlib import Path
import voluptuous as vol
from .const import ENTITY_KEYS
from .setup_validation import mapping_errors, UNITS as SETUP_UNITS
from .weather import Weather
from .learning import Learning
from .learning_analysis import analyze
from .battery_outlook import outlook
from .storage_pro import storage_pro
from .finance import finance, counter_rows
from .cockpit import cockpit
from .consumption import Consumption
from .simulation import simulate
from .energy_plan import energy_plan
from .decisions import Decisions
from .notifications import Notifications, FLAGS
from .tariffs import prices_for
from .planning import plan_consumers, cautious_rows
from .daily_cockpit import daily_cockpit
from .smart_assistant import assistant
from .tariff_manager import tariff_manager
from .control import Control
from .history import EnergyHistory
from .history_view import history_view, FLOW_FIELDS
from .heating import Heating
from .heating_advisor import heating_advice
from .heating_plan import heating_plan
from .energy_balance import balance, period, SECTIONS, SOURCES
from .savings import savings, window as saving_window, SECTIONS as SAVING_SECTIONS
from .mobility import plan_ev, ev_history, history_window, SECTIONS as EV_SECTIONS
from .reports import report, period_window, consumer_totals
from .view_profiles import ViewProfiles
from .season import analytics
from .health import health
from .monitor import live_monitor, pv_monitor, SECTIONS as MONITOR_SECTIONS
from .quality import forecast_quality
from .forecast_review import review as forecast_review
from .smart import forecast as smart_forecast
from .realtime import realtime, weather_scores
from .confidence import Confidence, patterns
from .model_weather import diagnostics as plant_diagnostics
from homeassistant.helpers.event import async_track_time_interval
from datetime import timedelta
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
    if 'legacy' not in entry.options and 'legacy' not in entry.data and str(entry.data.get('pv','')).startswith('sensor.foxess_modbus_wechselrichter_pv_power_wechselrichter'):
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
        current=config_for(hass,entries[0])
        changed={k:out[k] for k in SETUP_UNITS if out[k]!=current.get(k,'')}
        invalid=mapping_errors(changed,hass.states.get)
        if invalid: raise ValueError('Sensorzuordnung prüfen: '+', '.join(k+' ('+' / '.join(SETUP_UNITS[k])+')' for k in invalid))
        for k,lo,hi in [('latitude',-90,90),('longitude',-180,180),('capacity',0,100000),('reserve',0,100),('heater_kw',0,10000),('heat_target',5,35),('heat_flow',20,90),('heat_cop',1,8),('efficiency',0.01,1),('price',-10,100),('feed_price',-10,100),('battery_power',0,100000),('battery_efficiency',0.01,1)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c[k])
        from zoneinfo import ZoneInfo
        ZoneInfo(c['timezone']); out['timezone']=c['timezone']
        out['planes']=vol.Schema([{'kwp':vol.All(vol.Coerce(float),vol.Range(min=0,max=100000)),'azimuth':vol.All(vol.Coerce(float),vol.Range(min=-180,max=180)),'tilt':vol.All(vol.Coerce(float),vol.Range(min=0,max=90))}])(c['planes'])
        out['consumers']=vol.Schema([{'name':str,'entity':str,vol.Optional('power_entity',default=''):str,vol.Optional('energy_entity',default=''):str,vol.Optional('standby_w',default=10):vol.All(vol.Coerce(float),vol.Range(min=0,max=1000)),vol.Optional('cycle_power_w'):vol.All(vol.Coerce(float),vol.Range(min=1,max=100000)),vol.Optional('flexible',default=False):bool,vol.Optional('automatic',default=False):bool,vol.Optional('max_minutes',default=120):vol.All(vol.Coerce(int),vol.Range(min=1,max=1440)),vol.Optional('kw',default=0):vol.All(vol.Coerce(float),vol.Range(min=0,max=1000)),vol.Optional('minutes',default=60):vol.All(vol.Coerce(int),vol.Range(min=1,max=1440)),vol.Optional('priority',default=50):vol.All(vol.Coerce(int),vol.Range(min=1,max=100)),vol.Optional('min_soc',default=0):vol.All(vol.Coerce(float),vol.Range(min=0,max=100)),vol.Optional('start_hour',default=0):vol.All(vol.Coerce(int),vol.Range(min=0,max=23)),vol.Optional('end_hour',default=24):vol.All(vol.Coerce(int),vol.Range(min=1,max=24))}])(c.get('consumers',[]))
        out['consumer_learning_enabled']=bool(c.get('consumer_learning_enabled',False))
        for k in ('heat_plan_enabled','heat_plan_pv','heat_plan_recommend','heat_plan_costs','heat_plan_electric','heat_plan_pump','heat_plan_pellet'):out[k]=bool(c.get(k,DEFAULTS[k]))
        for k,lo,hi in [('heat_plan_cop',1,10),('heat_plan_pump_kw',0,10000),('heat_plan_pellet_kw',0,10000)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        for k in ('assistant_enabled','assistant_devices','assistant_alerts','assistant_costs'):out[k]=bool(c.get(k,DEFAULTS[k]))
        out['assistant_margin']=vol.All(vol.Coerce(float),vol.Range(min=0,max=80))(c.get('assistant_margin',25))
        for x in out['consumers']:
            if not hass.states.get(x['entity']): raise ValueError('Verbraucher fehlt')
            for key, units in [('power_entity', ('W', 'kW')), ('energy_entity', ('Wh', 'kWh'))]:
                entity = x[key]
                if not entity: continue
                measurement = hass.states.get(entity)
                if not entity.startswith('sensor.') or measurement is None or measurement.attributes.get('unit_of_measurement') not in units:
                    raise ValueError(f"{x['name']}: {entity} hat Einheit {measurement.attributes.get('unit_of_measurement', 'unbekannt') if measurement else 'unbekannt'}; erwartet: {' / '.join(units)}.")
            if x['automatic'] and (not x['entity'].startswith('switch.') or x['entity']==out['heater'] or not x['flexible'] or x['kw']<=0 or x['max_minutes']<x['minutes'] or x['end_hour']<=x['start_hour']): raise ValueError('Ungültige Automatikfreigabe')
        if len({x['entity'] for x in out['consumers']})!=len(out['consumers']): raise ValueError('Doppelte Verbraucher')
        for k in ('brand','heater_type','heat_distribution'): out[k]=str(c.get(k,''))[:100]
        out['charts']=vol.Schema([vol.In(['pv','load','compare','soc','cost','sun','flow','history'])])(c.get('charts',DEFAULTS['charts']))
        out['chart_sizes']=vol.Schema({vol.In(['pv','load','compare','soc','cost','sun','flow','history']):vol.In(['small','wide'])})(c.get('chart_sizes',{}))
        out['chart_types']=vol.Schema({vol.In(['pv','load','compare','soc','cost','sun','flow','history']):vol.In(['bar','line'])})(c.get('chart_types',{}))
        out['charts']=list(dict.fromkeys(out['charts']))
        out['chart_style']=vol.In(['bar','line'])(c.get('chart_style','bar'))
        for k in ('hidden_tabs','hidden_cards','hidden_sections'):
            out[k]=vol.Schema([vol.All(str,vol.Length(max=150))])(c.get(k,[]))[:200]
        out['module_noct']=vol.All(vol.Coerce(float),vol.Range(min=20,max=80))(c.get('module_noct',45))
        out['module_temp_coeff']=vol.All(vol.Coerce(float),vol.Range(min=-1,max=0))(c.get('module_temp_coeff',-.4))
        out['planning_goal']=vol.In(['cost','self_use','autarky'])(c.get('planning_goal','cost'))
        out['planning_extra_reserve']=vol.All(vol.Coerce(float),vol.Range(min=0,max=100))(c.get('planning_extra_reserve',15))
        for k,lo,hi in [('storage_max_soc',0,100),('storage_weather_reserve',0,100),('storage_wear',0,10)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        for k in ('storage_pro_enabled','storage_pro_targets','storage_pro_cycles','storage_pro_tariff'):out[k]=bool(c.get(k,DEFAULTS[k]))
        for k in ('tariff_pro_enabled','tariff_pro_costs','tariff_pro_devices'):out[k]=bool(c.get(k,DEFAULTS[k]))
        out['tariff_pro_window_hours']=vol.All(vol.Coerce(int),vol.Range(min=1,max=12))(c.get('tariff_pro_window_hours',3))
        out['storage_pro_season']=vol.In(['auto','summer','transition','winter'])(c.get('storage_pro_season','auto'))
        for k in ('storage_pro_summer_buffer','storage_pro_transition_buffer','storage_pro_winter_buffer'):out[k]=vol.All(vol.Coerce(float),vol.Range(min=0,max=100))(c.get(k,DEFAULTS[k]))
        if out['storage_max_soc']<out['reserve']: raise ValueError('Maximaler SOC kleiner als Mindestreserve')
        for k in ('decision_learning','daily_decision_report','savings_analysis'): out[k]=bool(c.get(k,False))
        for k in ('notify_enabled', *FLAGS): out[k]=bool(c.get(k,False))
        out['notify_service']=str(c.get('notify_service','')).strip()
        if out['notify_enabled'] and (not out['notify_service'].startswith('notify.') or out['notify_service']=='notify.send_message' or not hass.services.has_service('notify',out['notify_service'][7:])): raise ValueError('Gültigen notify-Dienst auswählen')
        for k,lo,hi in [('notify_start',0,23),('notify_end',0,23),('notify_report_hour',0,23),('notify_load_minutes',1,180),('notify_surplus_minutes',1,180),('notify_tomorrow_hour',0,23),('notify_repeat_minutes',30,1440),('notify_max_per_day',1,5)]:
            out[k]=vol.All(vol.Coerce(int),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        for k,lo,hi in [('notify_pv_limit',0,100000),('notify_soc_limit',0,100),('notify_price_limit',-10,100),('notify_tariff_low_limit',-10,100),('notify_tariff_high_limit',-10,100),('notify_load_limit',0.01,100000),('notify_surplus_kw',0.1,100000),('notify_full_limit',1,100),('notify_anomaly_factor',1.1,10),('notify_anomaly_min_kw',0.1,100000)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        if out['notify_tariff_low_limit']>=out['notify_tariff_high_limit']:raise ValueError('Niedrige Preisgrenze muss unter hoher Preisgrenze liegen')
        for k in ('season_enabled','comparison_enabled','goals_enabled'): out[k]=bool(c.get(k,False))
        out['season_mode']=vol.In(['auto','summer','winter','vacation','transition'])(c.get('season_mode','auto'))
        for k,lo,hi in [('goal_load',0,10000000),('goal_cost',0,10000000),('goal_autarky',0,100)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        out['overview_order']=list(dict.fromkeys(vol.Schema([vol.In(DEFAULTS['overview_order'])])(c.get('overview_order',DEFAULTS['overview_order']))))
        out['health_enabled']=bool(c.get('health_enabled',False))
        out['optimizer_enabled']=bool(c.get('optimizer_enabled',False))
        out['storage_grid_sim']=bool(c.get('storage_grid_sim',False))
        for k,lo,hi in [('finance_reference_price',-1,100),('finance_fixed_monthly',0,100000),('finance_investment',0,10000000),('finance_annual_running',0,1000000)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        if -1 < out['finance_reference_price'] < 0: raise ValueError('Referenzpreis: -1 oder mindestens 0')
        for k,lo,hi in [('heat_loss_kw_k',0,100),('heat_balance',5,30),('heat_comparison_kwh',0.1,10000),('pellet_price_kg',0,100),('pellet_heat_value',1,10),('pellet_efficiency',0.1,1),('heat_pv_min',0.1,10000)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        out['pellet_entity']=str(c.get('pellet_entity','')).strip()
        if out['pellet_entity'] and not hass.states.get(out['pellet_entity']): raise ValueError('Ungültige Pelletsofen-Entität')
        for k,hi in [('saving_week_load',1000000),('saving_week_cost',1000000),('saving_week_autarky',100)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=0,max=hi))(c.get(k,DEFAULTS[k]))
        out['monitor_enabled']=bool(c.get('monitor_enabled',False))
        for k,lo,hi in [('monitor_age',0,1440),('monitor_pv_drop',5,95)]:
            out[k]=vol.All(vol.Coerce(int),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        for k in ('monitor_inverter','monitor_battery'):
            entity=str(c.get(k,'')).strip()
            if entity and not hass.states.get(entity): raise ValueError('Ungültige Statusentität: '+k)
            out[k]=entity
            out[k+'_normal']=str(c.get(k+'_normal','')).strip()[:250]
        out['ev_enabled']=bool(c.get('ev_enabled',False))
        for k,units in [('ev_soc_entity',('%',)),('ev_power_entity',('W','kW')),('ev_energy_entity',('Wh','kWh')),('ev_status_entity',None)]:
            entity=str(c.get(k,'')).strip();state=hass.states.get(entity) if entity else None
            if entity and (not state or (units and state.attributes.get('unit_of_measurement') not in units)):
                raise ValueError('Ungültiger Wallbox-Sensor: '+k)
            out[k]=entity
        for k,lo,hi in [('ev_manual_soc',-1,100),('ev_capacity',0,1000),('ev_target_soc',0,100),('ev_power_kw',0,1000),('ev_efficiency',0.1,1)]:
            out[k]=vol.All(vol.Coerce(float),vol.Range(min=lo,max=hi))(c.get(k,DEFAULTS[k]))
        if -1<out['ev_manual_soc']<0: raise ValueError('Manueller Fahrzeug-SOC: -1 oder 0–100')
        import re
        out['ev_departure']=str(c.get('ev_departure',DEFAULTS['ev_departure']))
        if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',out['ev_departure']): raise ValueError('Abfahrt als HH:MM eingeben')
        out['finance_recorder']=bool(c.get('finance_recorder',True))
        out['legacy']=bool(c.get('legacy',False))
        out['dynamic_tariff']=bool(c.get('dynamic_tariff',False))
        out['tariff_entity']=str(c.get('tariff_entity',''))
        if out['dynamic_tariff'] and (not out['tariff_entity'].startswith('sensor.') or not hass.states.get(out['tariff_entity'])): raise ValueError('Tarifsensor fehlt')
    except (ValueError,TypeError,KeyError,vol.Invalid) as err: return connection.send_error(msg['id'],'invalid_config',str(err))
    entry=entries[0]; hass.config_entries.async_update_entry(entry,options=out)
    # Keep the sidebar panel registered during a settings-triggered reload.
    hass.data[DOMAIN + '_keep_panel'] = True
    try:
        if not await hass.config_entries.async_reload(entry.entry_id):
            return connection.send_error(msg['id'], 'reload_failed', 'Einstellungen gespeichert, Integration konnte nicht neu geladen werden.')
    finally:
        hass.data.pop(DOMAIN + '_keep_panel', None)
    connection.send_result(msg['id'],config_for(hass,entry))

async def refresh_prediction(w):
    rows=list(w.learning.data.get('rows',[]))
    key=(w.data.get('updated'),len(rows),(rows or [{}])[-1].get('t'))
    if getattr(w,'smart_key',None)!=key:
        w.smart_cache=await w.hass.async_add_executor_job(smart_forecast,w.data.get('hours',{}),rows,w.c['timezone'],w.c['latitude'],w.c['longitude'])
        w.smart_key=key
    hours, days, model=w.smart_cache
    actual=None
    entity=w.c.get('yield_today')
    state=w.hass.states.get(entity) if entity else None
    if state and state.attributes.get('unit_of_measurement') in ('Wh','kWh'):
        try: actual=float(state.state)/(1000 if state.attributes['unit_of_measurement']=='Wh' else 1)
        except (ValueError,TypeError): pass
    if w.data.get('stale'): actual=None; rows=[]
    hours, days, live=realtime(hours,rows,w.c['timezone'],datetime.now(timezone.utc),actual)
    days={d:days[d] for d in w.data.get('days',{}) if d in days}
    w.prediction=(hours,days,model,live)
    return w.prediction

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/weather',vol.Optional('scope',default='full'):vol.In(['overview','overview_cockpit','assistant','full'])})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_weather(hass,connection,msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w: return connection.send_result(msg['id'],{})
    l=w.learning.summary(); c=w.consumption.summary(); state=hass.states.get(w.c['soc'])
    try: soc=float(state.state) if state else None
    except (ValueError,TypeError): soc=None
    hours, smart_days, model, live = await refresh_prediction(w)
    now=datetime.now(timezone.utc)
    sim={'reason':'Wetterdaten veraltet'} if w.data.get('stale') else simulate(hours,c['hourly'],l['factors'],w.c,soc,now,prices_for(hass,w.c))
    # Keep the live dashboard independent of detailed planning and diagnostics.
    if msg.get('scope') in ('overview','overview_cockpit','assistant'):
        seasonal = {}
        if w.c.get('season_enabled') or w.c.get('goals_enabled'):
            seasonal = await hass.async_add_executor_job(analytics,list(w.learning.data.get('rows',[])),list(w.consumption.data.get('rows',[])),list(w.history.rows),{**w.c,'comparison_enabled':False})
        result={**w.data,'hours':hours,'smart_days':smart_days,'learning':l,'consumption':c,'simulation':sim,'seasonal':seasonal}
        if msg.get('scope') in ('overview_cockpit','assistant') and 'Tagescockpit' not in w.c.get('hidden_sections',[]):
            checked_soc=soc if state and state.attributes.get('unit_of_measurement')=='%' else None
            bounds=w.confidence.summary(smart_days,now)
            result['daily_cockpit']=await hass.async_add_executor_job(daily_cockpit,hours,smart_days,c['hourly'],bounds,sim,w.c,checked_soc,now,bool(w.data.get('stale')))
        if msg.get('scope')=='assistant' and w.c.get('assistant_enabled') and 'Smart Energy Assistant' not in w.c.get('hidden_sections',[]):
            checked_soc=soc if state and state.attributes.get('unit_of_measurement')=='%' else None
            bounds=w.confidence.summary(smart_days,now)
            result['assistant']=await hass.async_add_executor_job(assistant,hours,c['hourly'],bounds,w.c,checked_soc,now,prices_for(hass,w.c),bool(w.data.get('stale')))
        return connection.send_result(msg['id'],result)
    bounds=w.confidence.summary(smart_days,datetime.now(timezone.utc))
    plan=plan_consumers(cautious_rows(sim.get('rows',[]),bounds,w.c['timezone']),w.c['consumers'],w.c)
    strategy={} if w.data.get('stale') else await hass.async_add_executor_job(energy_plan,hours,c['hourly'],l['factors'],w.c,soc,datetime.now(timezone.utc),prices_for(hass,w.c),bounds,w.heating.summary())
    details=await hass.async_add_executor_job(cockpit,list(w.learning.data.get('rows',[])),hours,live,plan,w.c['timezone'],datetime.now(timezone.utc))
    connection.send_result(msg['id'],{**w.data,'cockpit':details,'health':health(w.learning.data.get('rows',[]),w.consumption.data.get('rows',[]),w.history.rows,w.c) if w.c.get('health_enabled') else {},'seasonal':await hass.async_add_executor_job(analytics,list(w.learning.data.get('rows',[])),list(w.consumption.data.get('rows',[])),list(w.history.rows),w.c),'decisions':w.decisions.summary(),'notifications':w.notifications.summary(),'strategy':strategy,'hours':hours,'smart_days':smart_days,'smart_model':model,'realtime':live,'confidence':w.confidence.summary(smart_days,datetime.now(timezone.utc)),'plant_diagnostics':plant_diagnostics(w.learning.data.get('rows',[])),'patterns':patterns(w.learning.data.get('rows',[]),w.c['timezone']),'weather_scores':weather_scores(w.learning.data.get('rows',[])),'forecast_quality':forecast_quality(w.learning.data.get('rows',[])), 'heating':w.heating.summary(),'learning':l,'consumption':c,'simulation':sim,'control':w.control.status(),'consumer_plan':plan})

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/forecast_review',vol.Optional('days',default=30):vol.In([7,30,90])})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_forecast_review(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    w = hass.data.get(DOMAIN, {}).get(entries[0].entry_id) if entries else None
    if not w or not hasattr(w, 'confidence'):
        return connection.send_error(msg['id'], 'not_ready', 'Prognosearchiv noch nicht verfügbar')
    if 'Tagesprognose-Vergleich' in w.c.get('hidden_sections', []):
        return connection.send_result(msg['id'], {})
    data = w.confidence.data
    result = await hass.async_add_executor_job(
        forecast_review, list(data.get('verified', [])), list(data.get('issued', {}).values()),
        w.c['timezone'], datetime.now(timezone.utc), msg.get('days',30))
    connection.send_result(msg['id'], result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/learning_analysis'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_learning_analysis(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    w = hass.data.get(DOMAIN, {}).get(entries[0].entry_id) if entries else None
    if not w or not hasattr(w, 'learning') or not hasattr(w, 'consumption'):
        return connection.send_error(msg['id'], 'not_ready', 'Lernarchiv noch nicht verfügbar')
    hidden = w.c.get('hidden_sections', [])
    pv_enabled = 'Lernanalyse' not in hidden
    load_enabled = 'Verbrauchsmuster' not in hidden
    result = await hass.async_add_executor_job(
        analyze, list(w.learning.data.get('rows', [])) if pv_enabled else [],
        list(w.consumption.data.get('rows', [])) if load_enabled else [],
        w.c['timezone'], datetime.now(timezone.utc), pv_enabled, load_enabled)
    connection.send_result(msg['id'], result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/tariff_pro'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_tariff_pro(hass, connection, msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w:return connection.send_error(msg['id'],'not_ready','Tarifmanager noch nicht verfügbar')
    if not w.c.get('tariff_pro_enabled') or 'Stromtarifmanager' in w.c.get('hidden_sections',[]):
        return connection.send_result(msg['id'],{})
    cfg=dict(w.c); now=datetime.now(timezone.utc)
    pred=getattr(w,'prediction',None)
    hours,days=(pred[0],pred[1]) if pred else ({},{})
    energy=cfg.get('tariff_pro_costs',True) or cfg.get('tariff_pro_devices',True)
    loads=w.consumption.summary()['hourly'] if energy else {}
    bounds=w.confidence.summary(days,now) if energy else {}
    state=hass.states.get(cfg.get('soc',''))
    try:soc=float(state.state) if state and state.attributes.get('unit_of_measurement')=='%' else None
    except (ValueError,TypeError):soc=None
    prices=prices_for(hass,{**cfg,'dynamic_tariff':True})
    result=await hass.async_add_executor_job(tariff_manager,hours,loads,bounds,cfg,soc,now,prices,bool(w.data.get('stale')))
    connection.send_result(msg['id'],result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/battery_outlook'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_battery_outlook(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    w = hass.data.get(DOMAIN, {}).get(entries[0].entry_id) if entries else None
    if not w or not hasattr(w, 'consumption') or not hasattr(w, 'confidence'):
        return connection.send_error(msg['id'], 'not_ready', 'Speicherprognose noch nicht verfügbar')
    hidden = w.c.get('hidden_sections', [])
    a, b = 'Speicherausblick' not in hidden, 'Wetterreserve' not in hidden
    pro=w.c.get('storage_pro_enabled') and 'Speichermanager PRO' not in hidden
    if not (a or b or pro):
        return connection.send_result(msg['id'], {})
    now = datetime.now(timezone.utc)
    state = hass.states.get(w.c['soc']) if w.c.get('soc') else None
    try:
        soc = float(state.state) if state and state.attributes.get('unit_of_measurement') == '%' else None
    except (ValueError, TypeError):
        soc = None
    pred = getattr(w, 'prediction', None)
    hours, days = (pred[0], pred[1]) if pred else ({}, {})
    loads = w.consumption.summary()['hourly']
    bounds = w.confidence.summary(days, now)
    result = await hass.async_add_executor_job(outlook, hours, loads, bounds, w.c, soc, now, bool(w.data.get('stale')), a, b) if a or b else {'as_of':int(now.timestamp())}
    if pro:
        history=list(getattr(getattr(w,'history',None),'rows',[])) if w.c.get('storage_pro_cycles',True) else []
        result['pro']=await hass.async_add_executor_job(storage_pro,hours,loads,bounds,history,dict(w.c),soc,now,prices_for(hass,w.c),bool(w.data.get('stale')))
    connection.send_result(msg['id'], result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/heating_advice'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_heating_advice(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    w = hass.data.get(DOMAIN, {}).get(entries[0].entry_id) if entries else None
    if not w or not hasattr(w, 'heating'):
        return connection.send_error(msg['id'], 'not_ready', 'Heizungsmanager noch nicht verfügbar')
    now = datetime.now(timezone.utc)
    pred = getattr(w, 'prediction', None)
    hours, days = (pred[0], pred[1]) if pred else ({}, {})
    plan_enabled=w.c.get('heat_plan_enabled') and '72-Stunden-Heizungsplan' not in w.c.get('hidden_sections',[])
    pv_enabled = 'PV-Heizfenster' not in w.c.get('hidden_sections', []) or (plan_enabled and w.c.get('heat_plan_pv',True))
    loads = w.consumption.summary()['hourly'] if pv_enabled else {}
    bounds = w.confidence.summary(days, now) if pv_enabled else {}
    result = await hass.async_add_executor_job(heating_advice, hours, loads, bounds, list(w.heating.rows), dict(w.c), now, bool(w.data.get('stale')))
    if plan_enabled:
        state=hass.states.get(w.c.get('soc',''))
        try:soc=float(state.state) if state and state.attributes.get('unit_of_measurement')=='%' else None
        except (ValueError,TypeError):soc=None
        result['plan']=await hass.async_add_executor_job(heating_plan,hours,loads,bounds,list(w.heating.rows),dict(w.c),now,soc,prices_for(hass,w.c),bool(w.data.get('stale')))
    connection.send_result(msg['id'], result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/arm','enabled':bool})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_arm(hass,connection,msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w: return connection.send_error(msg['id'],'not_found','Integration fehlt')
    await w.control.arm(msg['enabled'])
    connection.send_result(msg['id'],w.control.status())

async def _report_recorder(hass,w,now):
    """Shared bounded recorder snapshot for finance and reports."""
    from zoneinfo import ZoneInfo
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    import asyncio
    cfg=dict(w.c)
    local=now.astimezone(ZoneInfo(cfg['timezone']))
    start=int(datetime(local.year-2,local.month,1,tzinfo=ZoneInfo(cfg['timezone'])).timestamp())
    end=int(now.timestamp())//3600*3600
    sources={}
    for key,config_key in SOURCES.items():
        entity=cfg.get(config_key)
        state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        if unit in ('Wh','kWh'): sources[key]=(entity,unit)
    duplicates={v[0] for v in sources.values() if sum(x[0]==v[0] for x in sources.values())>1}
    sources={k:v for k,v in sources.items() if v[0] not in duplicates}
    recorder={};note='Nur lokales Archiv'
    if not cfg.get('finance_recorder',True):
        return recorder,'Recorder-Auswertung deaktiviert',sources
    if not sources: return recorder,'Keine gültigen Gesamtzähler zugeordnet',sources
    if not hasattr(w,'finance_lock'): w.finance_lock=asyncio.Lock()
    async with w.finance_lock:
        key=(tuple(sources.items()),start)
        cache=getattr(w,'finance_cache',None)
        if cache and cache[0]==key and now.timestamp()-cache[1]<1800:
            recorder=cache[2]
        else:
            try:
                raw=await get_instance(hass).async_add_executor_job(
                    statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),
                    datetime.fromtimestamp(end,timezone.utc),{x[0] for x in sources.values()},'hour',None,{'sum'})
                for entity,unit in sources.values():
                    state=hass.states.get(entity)
                    if not state or state.attributes.get('unit_of_measurement')!=unit: raise ValueError('Sensoreinheit geändert')
                recorder=await hass.async_add_executor_job(counter_rows,raw,sources,start,end)
                w.finance_cache=(key,now.timestamp(),recorder)
            except Exception:
                return {},'Recorder nicht verfügbar; nur lokales Archiv',sources
    return recorder,'HA-Recorder und lokales Archiv' if recorder else 'Keine Recorder-Zählerdifferenzen verfügbar',sources

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/finance'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_finance(hass, connection, msg):
    entries = hass.config_entries.async_entries(DOMAIN)
    w = hass.data.get(DOMAIN, {}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('learning','consumption','history')):
        return connection.send_error(msg['id'],'not_ready','Finanzdaten noch nicht verfügbar')
    if all(k in w.c.get('hidden_sections',[]) for k in ('Energie-Finanzmanager','Stromrechnungsprognose','PV-Amortisation')):
        return connection.send_result(msg['id'],{})
    now=datetime.now(timezone.utc)
    recorder,note,sources=await _report_recorder(hass,w,now)
    loads=list(w.consumption.data.get('rows',[]))
    if sources.get('load',('',None))[1]=='Wh':
        loads=[r for r in loads if r.get('unit')=='kWh']
    result=await hass.async_add_executor_job(finance,list(w.learning.data.get('rows',[])),loads,list(w.history.rows),recorder,w.c,now)
    result['source']=note
    connection.send_result(msg['id'],result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/energy_balance','days':vol.In([7,30,90])})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_energy_balance(hass,connection,msg):
    import asyncio
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('history','learning','consumption')):
        return connection.send_error(msg['id'],'not_ready','Energiebilanz noch nicht verfügbar')
    cfg=dict(w.c)
    if all(k in cfg.get('hidden_sections',[]) for k in SECTIONS):
        return connection.send_result(msg['id'],{})
    now=datetime.now(timezone.utc); days=msg['days']
    dates=period(now,cfg['timezone'],days)
    start,end=dates[0][1],dates[-1][2]
    sources={}
    for key,config_key in SOURCES.items():
        entity=cfg.get(config_key)
        state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        if unit in ('Wh','kWh'): sources[key]=(entity,unit)
    # A single counter cannot represent two different energy flows.
    duplicates={v[0] for v in sources.values() if sum(x[0]==v[0] for x in sources.values())>1}
    sources={k:v for k,v in sources.items() if v[0] not in duplicates}
    recorder={}; note='Lokale Archive'
    if cfg.get('finance_recorder',True) and sources:
        if not hasattr(w,'balance_lock'): w.balance_lock=asyncio.Lock()
        async with w.balance_lock:
            key=(tuple(sources.items()),start,end)
            cache=getattr(w,'balance_cache',None)
            if cache and cache[0]==key and now.timestamp()-cache[1]<1800:
                recorder=cache[2]
            else:
                try:
                    raw=await get_instance(hass).async_add_executor_job(
                        statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),
                        datetime.fromtimestamp(end,timezone.utc),{x[0] for x in sources.values()},'hour',None,{'sum'})
                    for entity,unit in sources.values():
                        state=hass.states.get(entity)
                        if not state or state.attributes.get('unit_of_measurement')!=unit: raise ValueError('Einheit geändert')
                    recorder=await hass.async_add_executor_job(counter_rows,raw,sources,start,end)
                    w.balance_cache=(key,now.timestamp(),recorder)
                except Exception:
                    note='Recorder nicht verfügbar; lokale Archive'
            if recorder: note='HA-Recorder und lokale Archive'
    load_rows=list(w.consumption.data.get('rows',[]))
    # Pre-3.7 imports of Wh counters did not record their normalization.
    if sources.get('load',('',None))[1]=='Wh':
        load_rows=[r for r in load_rows if r.get('unit')=='kWh']
    result=await hass.async_add_executor_job(balance,list(w.learning.data.get('rows',[])),load_rows,list(w.history.rows),recorder,cfg,now,days,list(sources))
    result['source']=note
    result['duplicates']=sorted(duplicates)
    connection.send_result(msg['id'],result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/savings'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_savings(hass,connection,msg):
    import asyncio
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('learning','consumption','history')):
        return connection.send_error(msg['id'],'not_ready','Energiesparcenter noch nicht verfügbar')
    cfg=dict(w.c)
    if all(k in cfg.get('hidden_sections',[]) for k in (SAVING_SECTIONS[0],*SAVING_SECTIONS[3:])):
        return connection.send_result(msg['id'],{})
    now=datetime.now(timezone.utc)
    start,_,_,end=saving_window(now,cfg['timezone'])
    sources={}
    for k in ('pv','load','grid','feed'):
        entity=cfg.get(SOURCES[k]);state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        if unit in ('Wh','kWh'): sources[k]=(entity,unit)
    duplicates={v[0] for v in sources.values() if sum(x[0]==v[0] for x in sources.values())>1}
    sources={k:v for k,v in sources.items() if v[0] not in duplicates}
    recorder={};note='Lokales Archiv'
    if cfg.get('finance_recorder',True) and sources:
        if not hasattr(w,'savings_lock'): w.savings_lock=asyncio.Lock()
        async with w.savings_lock:
            key=(tuple(sources.items()),start,end)
            cache=getattr(w,'savings_cache',None)
            if cache and cache[0]==key and now.timestamp()-cache[1]<1800:
                recorder=cache[2]
            else:
                try:
                    raw=await get_instance(hass).async_add_executor_job(
                        statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),
                        datetime.fromtimestamp(end,timezone.utc),{x[0] for x in sources.values()},'hour',None,{'sum'})
                    for entity,unit in sources.values():
                        state=hass.states.get(entity)
                        if not state or state.attributes.get('unit_of_measurement')!=unit: raise ValueError('Einheit geändert')
                    recorder=await hass.async_add_executor_job(counter_rows,raw,sources,start,end)
                    w.savings_cache=(key,now.timestamp(),recorder)
                except Exception:
                    note='Recorder nicht verfügbar; lokales Archiv'
            if recorder: note='HA-Recorder und lokales Archiv'
    loads=list(w.consumption.data.get('rows',[]))
    if sources.get('load',('',None))[1]=='Wh': loads=[r for r in loads if r.get('unit')=='kWh']
    result=await hass.async_add_executor_job(savings,list(w.learning.data.get('rows',[])),loads,list(w.history.rows),recorder,cfg,now,list(sources))
    result['source']=note
    connection.send_result(msg['id'],result)


@websocket_api.websocket_command({'type':'bamlabs_energy_manager/mobility'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_mobility(hass,connection,msg):
    import asyncio
    from math import isfinite
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('learning','consumption','confidence')):
        return connection.send_error(msg['id'],'not_ready','Wallbox-Management noch nicht verfügbar')
    cfg=dict(w.c);hidden=cfg.get('hidden_sections',[])
    if not cfg.get('ev_enabled'): return connection.send_result(msg['id'],{})
    now=datetime.now(timezone.utc);result={'as_of':int(now.timestamp())}
    def read_soc(entity):
        state=hass.states.get(entity) if entity else None
        try:
            v=float(state.state)
            return v if state.attributes.get('unit_of_measurement')=='%' and isfinite(v) and 0<=v<=100 else None
        except (AttributeError,ValueError,TypeError): return None
    if EV_SECTIONS[1] not in hidden:
        soc=read_soc(cfg.get('ev_soc_entity')) if cfg.get('ev_soc_entity') else cfg.get('ev_manual_soc')
        pred=await refresh_prediction(w) if not w.data.get('stale') else None
        hours,days=(pred[0],pred[1]) if pred else ({},{})
        result['plan']=await hass.async_add_executor_job(plan_ev,hours,w.consumption.summary()['hourly'],w.confidence.summary(days,now),cfg,now,soc,read_soc(cfg.get('soc')),prices_for(hass,cfg),bool(w.data.get('stale')))
    if EV_SECTIONS[2] not in hidden:
        entity=cfg.get('ev_energy_entity');state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        values={};note='Wallbox-Gesamtzähler in Wh/kWh zuordnen'
        start,end=history_window(now,cfg['timezone'])
        if unit in ('Wh','kWh'):
            note='Keine Recorder-Zählerdifferenzen verfügbar'
            if not hasattr(w,'ev_lock'): w.ev_lock=asyncio.Lock()
            async with w.ev_lock:
                key=(entity,unit,start,end);cache=getattr(w,'ev_cache',None)
                if cache and cache[0]==key and now.timestamp()-cache[1]<1800: values=cache[2]
                else:
                    try:
                        raw=await get_instance(hass).async_add_executor_job(statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),datetime.fromtimestamp(end,timezone.utc),{entity},'hour',None,{'sum'})
                        state=hass.states.get(entity)
                        if not state or state.attributes.get('unit_of_measurement')!=unit: raise ValueError('Einheit geändert')
                        values=await hass.async_add_executor_job(counter_rows,raw,{'ev':(entity,unit)},start,end)
                        w.ev_cache=(key,now.timestamp(),values)
                    except Exception: note='Recorder nicht verfügbar'
                if values: note='HA-Recorder'
        ref=cfg.get('finance_reference_price',-1)
        if ref==-1: ref=cfg.get('price')
        data=await hass.async_add_executor_job(ev_history,values,now,cfg['timezone'],ref)
        result['history']={**data,'source':note}
    connection.send_result(msg['id'],result)



@websocket_api.websocket_command({'type':'bamlabs_energy_manager/monitor'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_monitor(hass,connection,msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not hasattr(w,'learning'):
        return connection.send_error(msg['id'],'not_ready','Anlagenüberwachung noch nicht verfügbar')
    cfg=dict(w.c)
    if not cfg.get('monitor_enabled'): return connection.send_result(msg['id'],{})
    hidden=cfg.get('hidden_sections',[])
    now=datetime.now(timezone.utc)
    result={'as_of':int(now.timestamp())}
    if MONITOR_SECTIONS[0] not in hidden or MONITOR_SECTIONS[2] not in hidden:
        live=live_monitor(cfg,hass.states.get,now)
        if MONITOR_SECTIONS[0] not in hidden: result['sensors']=live['sensors']
        if MONITOR_SECTIONS[2] not in hidden:
            result['devices']={k:v for k,v in live.items() if k!='sensors'}
    if MONITOR_SECTIONS[1] not in hidden:
        result['pv']=await hass.async_add_executor_job(pv_monitor,list(w.learning.data.get('rows',[])),now,cfg['timezone'],cfg['monitor_pv_drop'])
    connection.send_result(msg['id'],result)

async def async_setup(hass, config):
    await hass.http.async_register_static_paths([StaticPathConfig('/bamlabs_energy_manager_static', str(Path(__file__).parent / 'frontend'), False)])
    websocket_api.async_register_command(hass, ws_history)
    websocket_api.async_register_command(hass, ws_config)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_weather)
    websocket_api.async_register_command(hass, ws_learning_analysis)
    websocket_api.async_register_command(hass, ws_forecast_review)
    websocket_api.async_register_command(hass, ws_battery_outlook)
    websocket_api.async_register_command(hass, ws_tariff_pro)
    websocket_api.async_register_command(hass, ws_arm)
    websocket_api.async_register_command(hass, ws_diagnostics)
    websocket_api.async_register_command(hass, ws_export)
    websocket_api.async_register_command(hass, ws_view_get)
    websocket_api.async_register_command(hass, ws_view_save)
    websocket_api.async_register_command(hass, ws_reports)
    websocket_api.async_register_command(hass, ws_report_consumers)
    websocket_api.async_register_command(hass, ws_finance)
    websocket_api.async_register_command(hass, ws_heating_advice)
    websocket_api.async_register_command(hass, ws_energy_balance)
    websocket_api.async_register_command(hass, ws_savings)
    websocket_api.async_register_command(hass, ws_mobility)
    websocket_api.async_register_command(hass, ws_monitor)
    return True

async def async_setup_entry(hass, entry):
    w=Weather(hass,entry,config_for(hass,entry))
    hass.data.setdefault(DOMAIN,{})[entry.entry_id]=w
    await w.start()
    w.learning=Learning(hass,entry,w)
    await w.learning.start()
    w.consumption=Consumption(hass,entry,w)
    await w.consumption.start()
    w.history=EnergyHistory(hass,entry,w)
    await w.history.start()
    w.heating=Heating(hass,entry,w)
    await w.heating.start()
    w.control=Control(hass,entry,w)
    await w.control.start()
    w.confidence=Confidence(hass,entry,w)
    await w.confidence.start()
    async def update_prediction(now=None):
        pred=await refresh_prediction(w)
        await w.confidence.update(pred[1],datetime.now(timezone.utc))
    w.prediction_cancel=async_track_time_interval(hass,update_prediction,timedelta(minutes=2))
    await update_prediction()
    w.decisions=Decisions(hass,entry,w)
    await w.decisions.start()
    w.notifications=Notifications(hass,entry,w)
    await w.notifications.start()
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    if not hass.data.get(DOMAIN + '_keep_panel'):
        await panel_custom.async_register_panel(hass, webcomponent_name='bamlabs-energy-manager-panel', frontend_url_path=PANEL, sidebar_title='BamLabs Energy Manager', sidebar_icon='mdi:home-lightning-bolt', module_url='/bamlabs_energy_manager_static/panel.js?v=5.3.0', require_admin=True)
    return True

async def async_unload_entry(hass, entry):
    ok = await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
    if ok:
        w=hass.data[DOMAIN].pop(entry.entry_id)
        await w.control.stop()
        w.prediction_cancel()
        w.notifications.stop()
        w.decisions.stop()
        w.learning.stop()
        w.consumption.stop()
        w.history.stop()
        w.heating.stop()
        w.stop()
        if not hass.data.get(DOMAIN + '_keep_panel'):
            frontend.async_remove_panel(hass, PANEL, warn_if_unknown=True)
    return ok

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/diagnostics'})
@websocket_api.require_admin
@callback
def ws_diagnostics(hass, connection, msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    if not entries: return connection.send_error(msg['id'],'not_found','Integration fehlt')
    c=config_for(hass,entries[0]); checks=[]
    for key, units in {'pv':['W','kW'],'load':['W','kW'],'yield_total':['Wh','kWh'],'load_total':['Wh','kWh'],'soc':['%'],'grid':['W','kW'],'feed':['W','kW']}.items():
        if key=='soc' and not c['capacity']: continue
        entity=c.get(key); state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        ok=bool(state and state.state not in ('unknown','unavailable') and unit in units)
        checks.append(dict(key=key,entity=entity,unit=unit,ok=ok,state=state.state if state else None))
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id)
    connection.send_result(msg['id'],dict(checks=checks,planes=len(c['planes']),weather_updated=w.data.get('updated') if w else None,weather_stale=w.data.get('stale',True) if w else True))

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/export'})
@websocket_api.require_admin
@callback
def ws_export(hass,connection,msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    if not entries: return connection.send_error(msg['id'],'not_found','Integration fehlt')
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id)
    if not w: return connection.send_error(msg['id'],'not_loaded','Integration nicht geladen')
    connection.send_result(msg['id'],dict(version=1,config=config_for(hass,entries[0]),learning=w.learning.data,consumption=w.consumption.data,energy_history=w.history.rows,heating=w.heating.rows))

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/history','days':vol.In([1,7,30,90,365,730])})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_history(hass, connection, msg):
    import asyncio
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('history','learning','consumption')):
        return connection.send_error(msg['id'],'not_ready','Historie noch nicht verfügbar')
    cfg=dict(w.c)
    now=datetime.now(timezone.utc)
    end=int(now.timestamp())//3600*3600
    start=end-msg['days']*86400
    sources={}; missing={}
    for k in FLOW_FIELDS:
        entity=cfg.get(k+'_total')
        state=hass.states.get(entity) if entity else None
        unit=state.attributes.get('unit_of_measurement') if state else None
        if unit in ('Wh','kWh'):
            sources[k]=(entity,unit)
        else:
            missing[k]='Gesamtzähler fehlt oder Einheit ist nicht Wh/kWh'
    # Do not use the same physical counter for two flows.
    duplicates={v[0] for v in sources.values() if sum(x[0]==v[0] for x in sources.values())>1}
    for k in list(sources):
        if sources[k][0] in duplicates:
            missing[k]='Gesamtzähler mehrfach zugeordnet'
            del sources[k]
    recorder={}; note='Nur lokales Archiv'
    if cfg.get('finance_recorder',True) and sources:
        if not hasattr(w,'history_view_lock'): w.history_view_lock=asyncio.Lock()
        async with w.history_view_lock:
            key=(tuple(sources.items()),start,end)
            cache=getattr(w,'history_view_cache',None)
            if cache and cache[0]==key and now.timestamp()-cache[1]<1800:
                recorder=cache[2]
            else:
                try:
                    raw=await get_instance(hass).async_add_executor_job(
                        statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),
                        datetime.fromtimestamp(end,timezone.utc),{x[0] for x in sources.values()},'hour',None,{'sum'})
                    for entity,unit in sources.values():
                        state=hass.states.get(entity)
                        if not state or state.attributes.get('unit_of_measurement')!=unit: raise ValueError('Einheit geändert')
                    recorder=await hass.async_add_executor_job(counter_rows,raw,sources,start,end)
                    w.history_view_cache=(key,now.timestamp(),recorder)
                except Exception:
                    note='Recorder nicht verfügbar; nur lokales Archiv'
            if recorder: note='HA-Recorder und lokales Archiv'
            elif note=='Nur lokales Archiv': note='Keine Recorder-Zählerdifferenzen verfügbar; nur lokales Archiv'
    elif not cfg.get('finance_recorder',True):
        note='Recorder-Auswertung deaktiviert; nur lokales Archiv'
    local=[{k:v for k,v in r.items() if k not in missing} for r in w.history.rows]
    rows=await hass.async_add_executor_job(history_view,list(w.learning.data.get('rows',[])),list(w.consumption.data.get('rows',[])),local,recorder,start,end,cfg['timezone'],msg['days']==1)
    connection.send_result(msg['id'],{'rows':rows,'source':note,'missing':missing})

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/reports','period':vol.In(['day','week','month','year'])})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_reports(hass, connection, msg):
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w or not all(hasattr(w,k) for k in ('learning','consumption','history')):
        return connection.send_error(msg['id'],'not_ready','Energieberichte noch nicht verfügbar')
    now=datetime.now(timezone.utc)
    cfg=dict(w.c)
    recorder,note,sources=await _report_recorder(hass,w,now)
    loads=list(w.consumption.data.get('rows',[]))
    if sources.get('load',('',None))[1]=='Wh':
        loads=[r for r in loads if r.get('unit')=='kWh']
    ref=cfg.get('finance_reference_price',-1)
    if ref==-1: ref=cfg.get('price')
    if ref is not None and ref<0: ref=None
    rows=await hass.async_add_executor_job(report,list(w.learning.data.get('rows',[])),loads,list(w.history.rows),cfg['timezone'],msg['period'],now,recorder,ref,cfg.get('feed_price'),True)
    connection.send_result(msg['id'],{'rows':rows,'source':note,'reference_price':ref,'feed_price':cfg.get('feed_price')})

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/report_consumers','period':vol.In(['day','week','month','year']),'label':vol.All(str,vol.Length(max=10))})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_report_consumers(hass,connection,msg):
    """Explicit, bounded device counter report. No background query."""
    import asyncio
    from homeassistant.helpers.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period
    entries=hass.config_entries.async_entries(DOMAIN)
    w=hass.data.get(DOMAIN,{}).get(entries[0].entry_id) if entries else None
    if not w:return connection.send_error(msg['id'],'not_ready','Integration nicht verfügbar')
    cfg=dict(w.c)
    if 'Berichts-Verbraucher' in cfg.get('hidden_sections',[]):
        return connection.send_error(msg['id'],'disabled','Verbraucherberichte ausgeblendet')
    now=datetime.now(timezone.utc)
    try:
        start,end=period_window(msg['label'],msg['period'],cfg['timezone'])
        end=min(end,int(now.timestamp())//3600*3600)
        if end<start or start<now.timestamp()-4*366*86400:raise ValueError('Zeitraum außerhalb der verfügbaren Historie')
    except (ValueError,OverflowError):
        return connection.send_error(msg['id'],'invalid_period','Ungültiger Zeitraum')
    devices=[]; seen=set(); excluded=0
    for x in cfg.get('consumers',[]):
        sensor=x.get('energy_entity') or x.get('entity')
        st=hass.states.get(sensor) if sensor else None
        unit=st.attributes.get('unit_of_measurement') if st else None
        if not str(sensor).startswith('sensor.') or unit not in ('Wh','kWh') or sensor in seen:
            excluded+=1;continue
        seen.add(sensor);devices.append({'name':x['name'],'entity':x['entity'],'sensor':sensor,'unit':unit})
    # Limit one query to 40 distinct meters. Explicitly report omitted devices.
    excluded+=max(0,len(devices)-40);devices=devices[:40]
    if not hasattr(w,'report_device_lock'):w.report_device_lock=asyncio.Lock()
    if w.report_device_lock.locked():
        return connection.send_error(msg['id'],'busy','Eine Verbraucherabfrage läuft bereits')
    result=[]
    async with w.report_device_lock:
        try:
            if end>start:
                for i in range(0,len(devices),4):
                    batch=devices[i:i+4]
                    raw=await get_instance(hass).async_add_executor_job(statistics_during_period,hass,datetime.fromtimestamp(start-3600,timezone.utc),datetime.fromtimestamp(end,timezone.utc),{x['sensor'] for x in batch},'hour',None,{'sum'})
                    for x in batch:
                        state=hass.states.get(x['sensor'])
                        if not state or state.attributes.get('unit_of_measurement')!=x['unit']:raise ValueError('Sensoreinheit geändert')
                    result.extend(await hass.async_add_executor_job(consumer_totals,raw,batch,start,end))
        except Exception:
            return connection.send_error(msg['id'],'recorder_error','Verbraucherstatistik nicht verfügbar')
    connection.send_result(msg['id'],{'label':msg['label'],'period':msg['period'],'start':start,'end':end,'rows':result,'excluded':excluded})

def _view_profiles(hass,connection):
    entries=hass.config_entries.async_entries(DOMAIN)
    user=connection.user
    if not entries or not user or not user.id:return None,None
    key=entries[0].entry_id
    profiles=hass.data.setdefault(DOMAIN+'_view_profiles',{})
    if key not in profiles:profiles[key]=ViewProfiles(storage.Store(hass,1,'bamlabs_views_'+key))
    return profiles[key],user.id

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/view_get'})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_view_get(hass,connection,msg):
    profiles,user=_view_profiles(hass,connection)
    if not profiles:return connection.send_error(msg['id'],'not_ready','Benutzerprofil nicht verfügbar')
    try:result=await profiles.get(user)
    except Exception:return connection.send_error(msg['id'],'storage_error','Benutzerprofil konnte nicht gelesen werden')
    connection.send_result(msg['id'],result)

@websocket_api.websocket_command({'type':'bamlabs_energy_manager/view_save','expected':vol.All(int,vol.Range(min=0)),'view':dict})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_view_save(hass,connection,msg):
    profiles,user=_view_profiles(hass,connection)
    if not profiles:return connection.send_error(msg['id'],'not_ready','Benutzerprofil nicht verfügbar')
    try:result=await profiles.save(user,msg['expected'],msg['view'])
    except Exception:return connection.send_error(msg['id'],'storage_error','Benutzerprofil konnte nicht gespeichert werden')
    connection.send_result(msg['id'],result)
