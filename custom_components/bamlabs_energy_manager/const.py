DOMAIN = 'bamlabs_energy_manager'
ENTITY_KEYS = ['pv','load','soc','heater','yield_total','forecast','tomorrow','grid','feed','charge','discharge','yield_today','load_today','grid_today','feed_today','heater_runtime','heater_energy','outdoor','indoor','hour_pv','hour_load','load_total','grid_total','feed_total','charge_total','discharge_total','heater_total']
DEFAULTS = {**dict.fromkeys(ENTITY_KEYS, ''), 'capacity':0.0,'reserve':10.0,'heater_kw':0.0,'heater_type':'Keine','brand':'Sonstige','planes':[], 'efficiency':0.8,'latitude':None,'longitude':None,'timezone':'','consumers':[], 'price':0.25,'feed_price':0.0,'legacy':False,'battery_power':5.0,'battery_efficiency':0.9,'dynamic_tariff':False,'tariff_entity':''}

DEFAULTS.update(charts=['pv','compare','flow','history'], chart_style='bar')

DEFAULTS.update(chart_sizes={}, chart_types={})

DEFAULTS.update(heat_target=21.0, heat_flow=55.0, heat_cop=2.5, heat_distribution="Heizkörper")

DEFAULTS.update(hidden_tabs=[], hidden_cards=[], hidden_sections=[], module_noct=45.0, module_temp_coeff=-0.4)

DEFAULTS.update(planning_goal='cost', planning_extra_reserve=15.0)

DEFAULTS.update(storage_max_soc=100.0, storage_weather_reserve=20.0, storage_wear=0.03, storage_grid_sim=False)

DEFAULTS.update(optimizer_enabled=False)

DEFAULTS.update(decision_learning=False, daily_decision_report=False, savings_analysis=False)

DEFAULTS.update(notify_enabled=False, notify_low_pv=False, notify_low_soc=False, notify_cheap=False, notify_daily=False, notify_high_load=False, notify_service='', notify_start=7, notify_end=22, notify_report_hour=20, notify_pv_limit=5.0, notify_soc_limit=15.0, notify_price_limit=0.15, notify_load_limit=8.0, notify_load_minutes=10, notify_surplus=False, notify_full_soc=False, notify_reserve_soc=False, notify_tomorrow=False, notify_load_anomaly=False, notify_surplus_kw=2.0, notify_surplus_minutes=10, notify_full_limit=99.0, notify_tomorrow_hour=18, notify_anomaly_factor=1.6, notify_anomaly_min_kw=0.5, notify_repeat_minutes=120, notify_max_per_day=1)

DEFAULTS.update(season_enabled=False, season_mode='auto', comparison_enabled=False, goals_enabled=False, goal_load=500.0, goal_cost=100.0, goal_autarky=70.0, overview_order=['live','forecast','season','goals'])

DEFAULTS.update(health_enabled=False)

DEFAULTS.update(finance_reference_price=-1.0, finance_fixed_monthly=0.0, finance_investment=0.0, finance_annual_running=0.0, finance_recorder=True)

DEFAULTS.update(heat_loss_kw_k=0.0, heat_balance=17.0, heat_comparison_kwh=10.0, pellet_price_kg=0.0, pellet_heat_value=4.8, pellet_efficiency=0.85, heat_pv_min=1.0, pellet_entity="")

DEFAULTS.update(saving_week_load=0.0, saving_week_cost=0.0, saving_week_autarky=0.0)

DEFAULTS.update(ev_enabled=False, ev_soc_entity="", ev_power_entity="", ev_energy_entity="", ev_status_entity="", ev_manual_soc=-1.0, ev_capacity=0.0, ev_target_soc=80.0, ev_power_kw=0.0, ev_efficiency=0.9, ev_departure="07:00")

DEFAULTS.update(monitor_enabled=False, monitor_age=15, monitor_pv_drop=25, monitor_inverter="", monitor_inverter_normal="", monitor_battery="", monitor_battery_normal="")

DEFAULTS.update(consumer_learning_enabled=False)

DEFAULTS.update(assistant_enabled=False, assistant_devices=True, assistant_alerts=True, assistant_costs=True, assistant_margin=25.0)

DEFAULTS.update(heat_plan_enabled=False, heat_plan_pv=True, heat_plan_recommend=True, heat_plan_costs=True, heat_plan_electric=False, heat_plan_pump=False, heat_plan_pellet=False, heat_plan_cop=3.0, heat_plan_pump_kw=0.0, heat_plan_pellet_kw=0.0)

DEFAULTS.update(storage_pro_enabled=False,storage_pro_targets=True,storage_pro_cycles=True,storage_pro_tariff=False,storage_pro_season='auto',storage_pro_summer_buffer=0.0,storage_pro_transition_buffer=5.0,storage_pro_winter_buffer=10.0)

DEFAULTS.update(tariff_pro_enabled=False,tariff_pro_costs=True,tariff_pro_devices=True,tariff_pro_window_hours=3,notify_tariff_low=False,notify_tariff_high=False,notify_tariff_low_limit=.12,notify_tariff_high_limit=.35)
