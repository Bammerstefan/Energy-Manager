"""Explicit hourly all-in EUR/kWh tariff intervals; no implicit fallback."""
from datetime import datetime
from math import isfinite

def parse_prices(raw):
    if not isinstance(raw,list): raise ValueError('Preisliste muss eine Liste sein')
    result={}
    for row in raw:
        start=datetime.fromisoformat(row['start'].replace('Z','+00:00'))
        if start.tzinfo is None or start.timestamp()%3600: raise ValueError('Stundenbeginn mit Zeitzone erforderlich')
        price=float(row['price'])
        if not isfinite(price) or not -10<=price<=100: raise ValueError('Ungültiger Preis')
        key=int(start.timestamp())+3600
        if key in result: raise ValueError('Doppelter Stundenpreis')
        result[key]=price
    return result

def prices_for(hass,c):
    if not c.get('dynamic_tariff'): return None
    state=hass.states.get(c.get('tariff_entity',''))
    if not state or state.state in ('unknown','unavailable'): return {}
    try: return parse_prices(state.attributes.get('prices'))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError): return {}
