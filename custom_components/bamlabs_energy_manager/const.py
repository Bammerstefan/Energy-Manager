DOMAIN = 'bamlabs_energy_manager'
ENTITY_KEYS = ['pv','load','soc','heater','yield_total','forecast','tomorrow','grid','feed','charge','discharge','yield_today','load_today','grid_today','feed_today','heater_runtime','heater_energy','outdoor','indoor','hour_pv','hour_load']
DEFAULTS = {**dict.fromkeys(ENTITY_KEYS, ''), 'capacity':0.0,'reserve':10.0,'heater_kw':0.0,'heater_type':'Keine','brand':'Sonstige','planes':[], 'efficiency':0.8,'latitude':None,'longitude':None,'timezone':'','consumers':[], 'price':0.25,'feed_price':0.0,'legacy':False}
