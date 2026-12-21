"""Read-only plant monitoring. No switching, recorder queries or new storage."""
from datetime import datetime, time, timedelta
from math import isfinite
from statistics import median
from zoneinfo import ZoneInfo

SECTIONS = ('Sensorprüfung', 'PV-Ertragsüberwachung', 'Speicher- und Wechselrichterstatus')
POWER = ('W', 'kW')
ENERGY = ('Wh', 'kWh')
SENSORS = (
    ('pv', 'PV-Leistung', POWER), ('load', 'Hausleistung', POWER),
    ('grid', 'Netzbezug', POWER), ('feed', 'Einspeisung', POWER),
    ('charge', 'Speicherladung', POWER), ('discharge', 'Speicherentladung', POWER),
    ('soc', 'Speicher-Ladestand', ('%',)),
    ('yield_total', 'PV-Gesamtzähler', ENERGY), ('load_total', 'Haus-Gesamtzähler', ENERGY),
    ('grid_total', 'Netzbezug-Gesamtzähler', ENERGY), ('feed_total', 'Einspeise-Gesamtzähler', ENERGY),
    ('charge_total', 'Lade-Gesamtzähler', ENERGY), ('discharge_total', 'Entlade-Gesamtzähler', ENERGY),
)
STATUS = (('monitor_inverter', 'Wechselrichterstatus', None), ('monitor_battery', 'Speicherstatus', None))


def numeric(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)


def inspect_sensor(key, label, units, entity, get_state, now, max_age=0, normal=''):
    r = dict(key=key, label=label, entity=entity or '', value=None, unit='', age=None)
    def finish(level, reason):
        return {**r, 'level': level, 'reason': reason}
    if not entity:
        return finish('missing', 'Nicht zugeordnet')
    state = get_state(entity)
    if state is None:
        return finish('warning', 'Entität nicht gefunden')
    raw = str(state.state)
    r['unit'] = str(state.attributes.get('unit_of_measurement') or '')
    if raw.strip().lower() in ('unknown', 'unavailable', '', 'none'):
        return finish('warning', 'Messwert nicht verfügbar')
    if units:
        if r['unit'] not in units:
            return finish('warning', 'Erwartete Einheit: ' + ' / '.join(units))
        try:
            v = float(raw)
        except (ValueError, TypeError):
            return finish('warning', 'Kein numerischer Messwert')
        if not isfinite(v):
            return finish('warning', 'Kein endlicher Messwert')
        r['value'] = v
        if v < 0 or (key == 'soc' and v > 100):
            return finish('warning', 'Wert außerhalb des erwarteten Bereichs (Zuordnung/Vorzeichen prüfen)')
    else:
        r['value'] = raw[:250]
        if normal and raw.strip().casefold() != normal.strip().casefold():
            return finish('warning', 'Abweichung vom selbst eingetragenen Normalstatus')
    reported = getattr(state, 'last_reported', None)
    if reported is not None:
        r['age'] = max(0, round((now - reported).total_seconds()))
    if max_age and units == POWER and r['age'] is not None and r['age'] > max_age * 60:
        return finish('notice', 'Seit längerem keine Meldung an Home Assistant (kein Ausfallnachweis)')
    if not units and not normal:
        return finish('notice', 'Originalstatus, keine automatische Bewertung')
    return finish('ok', 'Messwert plausibel' if units else 'Entspricht eingetragenem Normalstatus')


def live_monitor(cfg, get_state, now):
    rows = [inspect_sensor(k,n,u,cfg.get(k),get_state,now,cfg.get('monitor_age',15)) for k,n,u in SENSORS]
    status = [inspect_sensor(k,n,u,cfg.get(k),get_state,now,normal=cfg.get(k+'_normal','')) for k,n,u in STATUS]
    soc = next(r for r in rows if r['key']=='soc')
    reserve = cfg.get('reserve',0)
    return {'sensors': rows, 'devices': status, 'reserve':reserve,
            'soc':soc['value'] if soc['level']=='ok' else None,
            'below_reserve': soc['level']=='ok' and soc['value']<reserve}


def pv_monitor(rows, now, zone, threshold):
    """Compare only archived, completed daytime intervals, not future forecasts."""
    tz=ZoneInfo(zone)
    today=now.astimezone(tz).date()
    recent_start=today-timedelta(days=7)
    prior_start=today-timedelta(days=35)
    start=datetime.combine(prior_start,time.min,tz).timestamp()
    end=datetime.combine(today,time.min,tz).timestamp()
    recent, prior, days = [], [], {}
    for i in range(7):
        d=recent_start+timedelta(days=i)
        days[d]={'date':d.isoformat(),'hours':0,'actual':None,'expected':None}
    seen=set()
    for r in rows:
        t,p,a=r.get('t'),r.get('p'),r.get('a')
        if not all(numeric(v) for v in (t,p,a)) or not start<=t<end or t%3600 or p<.5 or a<0 or t in seen:
            continue
        seen.add(t)
        day=datetime.fromtimestamp(t,tz).date()
        if day in days:
            d=days[day]; d['hours']+=1
            d['actual']=(d['actual'] or 0)+a;d['expected']=(d['expected'] or 0)+p
        cloud=r.get('cloud')
        if numeric(cloud) and 0<=cloud<=25:
            (recent if day>=recent_start else prior).append((day,a/p))
    def summarize(items):
        count=len(items); day_count=len({d for d,v in items})
        return {'hours':count,'days':day_count,'ratio':median(v for d,v in items) if count>=20 and day_count>=3 else None}
    a,b=summarize(recent),summarize(prior)
    change=(a['ratio']/b['ratio']-1)*100 if a['ratio'] is not None and b['ratio'] is not None and b['ratio']>0 else None
    return {'recent':a,'prior':b,'change':change,'threshold':threshold,
            'warning':change is not None and change<=-threshold,'days':list(days.values())}
