import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/heating_advisor.py'
spec=importlib.util.spec_from_file_location('heating_advisor',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class HeatingTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,30,tzinfo=timezone.utc)
        self.t=int(self.now.timestamp())//3600*3600
        self.cfg=dict(timezone='Europe/Vienna',heat_loss_kw_k=.5,heat_balance=17,heat_comparison_kwh=10,finance_reference_price=.30,price=.25,heat_cop=2.5,pellet_heat_value=5,pellet_efficiency=.8,pellet_price_kg=.4,heat_pv_min=1)
        self.hours={str(self.t+i*3600):dict(temp=7,smart=8) for i in range(1,72)}
        self.loads={k:2 for k in self.hours}
    def run_advice(self, **kw):
        return m.heating_advice(self.hours,self.loads,{},kw.get('rows',[]),self.cfg,self.now,kw.get('stale',False))
    def test_cost_and_partial_hour(self):
        d=self.run_advice()
        self.assertAlmostEqual(d['costs']['pump_cost'],1.2)
        self.assertAlmostEqual(d['costs']['pellet_cost'],1)
        self.assertEqual(d['demand']['days'][0]['heat'],52.5)
        self.assertEqual(d['demand']['days'][1]['heat'],120)
        self.assertEqual(d['pv']['known'],48)
        self.assertEqual(d['pv']['windows'][0]['energy'],192)
    def test_gap_and_staleness(self):
        del self.hours[str(self.t+3*3600)]
        d=self.run_advice()
        self.assertFalse(d['demand']['days'][0]['complete'])
        self.assertEqual(d['pv']['known'],47)
        self.assertEqual(len(d['pv']['windows']),2)
        d=self.run_advice(stale=True)
        self.assertIsNone(d['demand']['days'][0]['heat'])
        self.assertEqual(d['pv']['windows'],[])
    def test_learning_and_optional(self):
        self.cfg.update(heat_loss_kw_k=0,heater_type='Elektroheizung',pellet_price_kg=0)
        rows=[dict(t=self.t-i*3600,temp=7,a=2) for i in range(1,6)]
        self.assertEqual(self.run_advice(rows=rows)['demand']['days'][0]['heat'],21)
        self.assertEqual(self.run_advice(rows=rows[:4])['demand']['mode'],'missing')
        self.assertIsNone(self.run_advice()['costs']['pellet_cost'])
        self.cfg['hidden_sections']=['Wärmebedarfsprognose','PV-Heizfenster','Heizkostenvergleich']
        self.assertEqual(set(self.run_advice()),{'as_of'})
