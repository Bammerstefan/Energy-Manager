import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/mobility.py'
spec=importlib.util.spec_from_file_location('mobility',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class MobilityTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,10,30,tzinfo=timezone.utc)
        self.t=int(self.now.timestamp())//3600*3600
        self.cfg=dict(timezone='Europe/Vienna',ev_departure='15:00',ev_capacity=40,ev_power_kw=4,ev_target_soc=60,ev_efficiency=.8,capacity=0,price=.3,feed_price=.1)
        self.hours={str(self.t+i*3600):{'smart':8 if i>=3 else 0} for i in range(1,5)}
        self.loads={k:1 for k in self.hours}
    def plan(self,**kwargs):
        return m.plan_ev(self.hours,self.loads,{},self.cfg,self.now,kwargs.get('soc',40),kwargs.get('home_soc'),kwargs.get('prices'),kwargs.get('stale',False))
    def test_solar_and_mixed(self):
        d=self.plan()
        self.assertEqual(d['required'],10);self.assertEqual(d['known'],3)
        self.assertEqual(d['solar']['energy'],8);self.assertEqual(d['solar']['missing'],2)
        self.assertTrue(d['mixed']['complete']);self.assertEqual(d['mixed']['pv'],8);self.assertEqual(d['mixed']['grid'],2);self.assertEqual(d['mixed']['cost'],1.4)
        self.assertTrue(all(r['end']<=d['deadline'] for r in d['mixed']['rows']))
    def test_tariff_gap_and_forecast_gap(self):
        d=self.plan(prices={self.t+4*3600:.2})
        self.assertEqual(d['priced'],1)
        self.assertEqual(d['mixed']['energy'],4)
        self.assertEqual(d['solar']['energy'],8)
        del self.loads[str(self.t+3*3600)]
        self.assertEqual(self.plan()['known'],1)
    def test_storage_priority(self):
        self.cfg.update(capacity=20,reserve=10,battery_power=5,battery_efficiency=1,storage_max_soc=100)
        d=self.plan(home_soc=10)
        self.assertEqual(d['solar']['energy'],0)
        self.assertEqual(d['mixed']['pv'],0)
        self.assertIn('Hausspeichers',self.plan()['reason'])
    def test_no_target_or_stale(self):
        self.assertIn('bereits erreicht',self.plan(soc=80)['reason'])
        self.assertIn('fehlt',self.plan(soc=None)['reason'])
        self.assertIn('veraltet',self.plan(stale=True)['reason'])
        self.cfg['ev_power_kw']=0
        self.assertIn('konfigurieren',self.plan()['reason'])
    def test_history_dst_and_unknown(self):
        now=datetime(2026,10,26,12,tzinfo=timezone.utc)
        a,b=m.history_window(now,'Europe/Vienna')
        d=m.ev_history({b-3600:{'ev':2}},now,'Europe/Vienna',.3)
        self.assertEqual(d['week']['expected'],169);self.assertEqual(d['month']['expected'],721)
        self.assertEqual(d['month']['energy'],2);self.assertEqual(d['month']['reference_cost'],.6)
        self.assertIsNone(d['days'][0]['kwh'])
        self.assertIsNone(m.ev_history({},now,'Europe/Vienna',.3)['month']['energy'])
    def test_departure_cross_day(self):
        self.cfg['ev_departure']='07:00'
        deadline=m.departure(self.now,'Europe/Vienna','07:00')
        self.assertEqual(datetime.fromtimestamp(deadline,timezone.utc).day,22)
