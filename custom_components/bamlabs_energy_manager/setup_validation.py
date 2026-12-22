"""Sensor mapping validation, shared by onboarding and explicit mapping changes."""
from math import isfinite

POWER = ('W', 'kW')
ENERGY = ('Wh', 'kWh')
UNITS = {**dict.fromkeys(('pv','load','grid','feed','charge','discharge'), POWER),
         'soc': ('%',),
         **dict.fromkeys(('yield_total','load_total','grid_total','feed_total','charge_total','discharge_total'), ENERGY)}

def mapping_errors(mapping, get_state, required=()):
    errors={}
    for role, entity in mapping.items():
        if role not in UNITS:
            continue
        if not entity:
            if role in required: errors[role]='required_sensor'
            continue
        if not isinstance(entity,str) or not entity.startswith('sensor.'):
            errors[role]='invalid_sensor'
            continue
        s=get_state(entity)
        if s is None:
            errors[role]='invalid_sensor'
            continue
        if s.attributes.get('unit_of_measurement') not in UNITS[role]:
            errors[role]='invalid_unit'
            continue
        if role=='soc':
            try: value=float(s.state)
            except (ValueError,TypeError): continue
            if isfinite(value) and not 0<=value<=100: errors[role]='invalid_soc'
    for role in required:
        if not mapping.get(role): errors[role]='required_sensor'
    return errors
