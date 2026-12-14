DOMAIN = 'bamlabs_energy_manager'
ENTITY_KEYS = ['pv','load','soc','heater','yield_total','forecast','tomorrow','grid','feed','charge','discharge','yield_today','load_today','grid_today','feed_today','heater_runtime','heater_energy','outdoor','indoor','hour_pv','hour_load','load_total','grid_total','feed_total','charge_total','discharge_total','heater_total']
DEFAULTS = {**dict.fromkeys(ENTITY_KEYS, ''), 'capacity':0.0,'reserve':10.0,'heater_kw':0.0,'heater_type':'Keine','brand':'Sonstige','planes':[], 'efficiency':0.8,'latitude':None,'longitude':None,'timezone':'','consumers':[], 'price':0.25,'feed_price':0.0,'legacy':False,'battery_power':5.0,'battery_efficiency':0.9,'dynamic_tariff':False,'tariff_entity':''}

DEFAULTS.update(charts=['pv','compare','flow','history'], chart_style='bar')

DEFAULTS.update(chart_sizes={}, chart_types={})

DEFAULTS.update(heat_target=21.0, heat_flow=55.0, heat_cop=2.5, heat_distribution="Heizkörper")

DEFAULTS.update(hidden_tabs=[], hidden_cards=[], hidden_sections=[], module_noct=45.0, module_temp_coeff=-0.4)

DEFAULTS.update(planning_goal='cost', planning_extra_reserve=15.0)

DEFAULTS.update(storage_max_soc=100.0, storage_weather_reserve=20.0, storage_wear=0.03, storage_grid_sim=False)
