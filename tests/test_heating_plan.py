from datetime import datetime, timezone
from pathlib import Path
import importlib, sys, types, unittest
pkg=types.ModuleType('heat_plan_test');pkg.__path__=[str(Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager')];sys.modules[pkg.__name__]=pkg
m=importlib.import_module(pkg.__name__+'.heating_plan')

class HeatingPlanTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,12,30,tzinfo=timezone.utc)
        self.start=int(self.now.timestamp())//3600*3600+3600
        self.hours={str(self.start+(i+1)*3600):{'temp':7,'smart':8} for i in range(72)}
        self.loads={key:2 for key in self.hours}
        self.cfg={'timezone':'Europe/Vienna','heat_loss_kw_k':.5,'heat_balance':17,'heat_plan_cop':2.5,'pellet_heat_value':5,'pellet_efficiency':.8,'pellet_price_kg':.4,'heat_plan_pump_kw':6,'heat_plan_pellet_kw':6,'heater_kw':10,'price':.3,'capacity':0,'reserve':10,'battery_efficiency':1,'battery_power':3,'assistant_margin':25,'heat_plan_electric':True,'heat_plan_pump':True,'heat_plan_pellet':True,'heat_pv_min':1}
    def run_model(self,soc=None,prices=None,stale=False,archive=None):
        return m.heating_plan(self.hours,self.loads,{},archive or [],self.cfg,self.now,soc,prices,stale)
    def test_complete_comparison(self):
        a=self.run_model()
        self.assertEqual(a['known'],72);self.assertEqual(a['totals']['heat'],360)
        self.assertEqual(a['totals']['electric_cost'],108);self.assertEqual(a['totals']['pump_cost'],43.2);self.assertEqual(a['totals']['pellet_cost'],36)
        self.assertEqual(a['totals']['choices']['pellet'],72)
        self.assertEqual(a['totals']['pv_feed'],288)
        self.assertEqual(a['totals']['pv_heat_electric'],288);self.assertEqual(a['totals']['pv_heat_pump'],360)
        self.assertEqual(sum(r['hours'] for r in a['days']),72)
    def test_battery_and_missing_pv(self):
        self.cfg['capacity']=20
        a=self.run_model(0);self.assertLess(a['totals']['pv_feed'],288);self.assertEqual(a['rows'][0]['pv_feed'],1)
        self.assertEqual(self.run_model(None)['pv_known'],0)
        del self.loads[str(self.start+4*3600)]
        a=self.run_model(50);self.assertEqual(a['pv_known'],3);self.assertEqual(a['known'],72)
    def test_dynamic_missing_and_unknown_pellet_price(self):
        self.cfg['dynamic_tariff']=True
        a=self.run_model(prices={self.start+3600:.2})
        self.assertEqual(a['totals']['electric_cost_hours'],1);self.assertEqual(a['totals']['pellet_cost_hours'],72)
        self.assertEqual(sum(a['totals']['choices'].values()),1)
        self.cfg['pellet_price_kg']=0
        a=self.run_model(prices={int(k):.3 for k in self.hours})
        self.assertIsNone(a['totals']['pellet_cost']);self.assertEqual(sum(a['totals']['choices'].values()),0)
    def test_capacity_availability_and_optional(self):
        self.cfg.update(heat_plan_pellet=False,heat_plan_pump_kw=4)
        a=self.run_model();self.assertEqual(a['totals']['choices']['electric'],72)
        self.cfg.update(heat_plan_costs=False,heat_plan_pv=False)
        a=self.run_model();self.assertIsNone(a['totals']['electric_cost']);self.assertEqual(a['pv_known'],0);self.assertEqual(sum(a['totals']['choices'].values()),0)
    def test_learning_and_missing_weather(self):
        self.cfg.update(heat_loss_kw_k=0,heater_type='Elektroheizung')
        archive=[{'t':self.start-i*3600,'a':2,'temp':7} for i in range(2,7)]
        a=self.run_model(archive=archive);self.assertEqual(a['mode'],'learned');self.assertEqual(a['totals']['heat'],144)
        self.assertEqual(self.run_model(archive=archive[:4])['known'],0)
        del self.hours[str(self.start+3600)]
        self.assertEqual(self.run_model(archive=archive)['known'],71)
        self.assertEqual(self.run_model(stale=True)['status'],'stale')
