from datetime import datetime, timezone
from pathlib import Path
import importlib.util, unittest, sys, types
root=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager'
pkg=types.ModuleType('tariff_test_package');pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
from tariff_test_package.tariff_manager import tariff_manager,price_alerts

class TariffManagerTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,12,30,tzinfo=timezone.utc)
        self.start=int(self.now.timestamp())//3600*3600+3600
        self.hours={str(self.start+(i+1)*3600):{'smart':0} for i in range(168)}
        self.loads={k:1 for k in self.hours}
        self.cfg={'timezone':'Europe/Vienna','capacity':0,'reserve':10,'price':.3,'feed_price':.1,'consumers':[]}
    def run_model(self,prices=None,stale=False):
        return tariff_manager(self.hours,self.loads,{},self.cfg,None,self.now,prices,stale)
    def test_matched_comparison_and_negative(self):
        a=self.run_model({self.start:.2,self.start+3600:-.1,self.start+7200:.2,self.start+14400:.4})
        self.assertEqual(a['current'],.2);self.assertEqual(a['priced_hours'],3)
        self.assertEqual(a['totals']['matched'],3);self.assertAlmostEqual(a['totals']['dynamic'],.5)
        self.assertAlmostEqual(a['totals']['fixed'],.9);self.assertAlmostEqual(a['totals']['difference'],.4)
        self.assertEqual(a['windows'],[]);self.assertEqual(a['cheapest']['price'],-.1)
        self.assertEqual(sum(d['expected'] for d in a['days']),168)
    def test_gap_and_stale_price_independence(self):
        prices={self.start+3600:.1,self.start+7200:.2,self.start+10800:.3}
        del self.loads[str(self.start+7200)]
        a=self.run_model(prices)
        self.assertEqual(a['totals']['matched'],1);self.assertEqual(len(a['windows']),1)
        a=self.run_model(prices,True)
        self.assertIsNone(a['totals']['dynamic']);self.assertEqual(a['priced_hours'],3)
    def test_optional_and_missing(self):
        a=self.run_model();self.assertIsNone(a['totals']['fixed']);self.assertIsNone(a['current'])
        self.cfg.update(tariff_pro_costs=False,tariff_pro_devices=False)
        self.assertNotIn('totals',self.run_model())
    def test_devices_reserve_pv_and_grid_independent(self):
        self.hours[str(self.start+3600)]={'smart':4}
        self.cfg['consumers']=[{'entity':'switch.a','name':'A','flexible':True,'kw':2,'minutes':60,'priority':1},{'entity':'switch.b','name':'B','flexible':True,'kw':2,'minutes':60,'priority':2}]
        a=self.run_model({self.start+3600:.4,self.start+7200:-.1})
        self.assertEqual(a['devices'][0]['pv']['mode'],'pv')
        self.assertNotIn('mode',a['devices'][1]['pv'])
        self.assertAlmostEqual(a['devices'][0]['grid']['cost'],-.2)
        self.assertAlmostEqual(a['devices'][0]['grid']['difference'],1)
    def test_alerts_opt_in_only_current_dynamic(self):
        self.assertEqual(price_alerts(self.cfg,.5),{})
        self.cfg.update(dynamic_tariff=True,notify_tariff_low=True,notify_tariff_high=True)
        self.assertIn('tariff_low',price_alerts(self.cfg,-.1))
        self.assertIn('tariff_high',price_alerts(self.cfg,.5))
        self.assertEqual(price_alerts(self.cfg,None),{})

if __name__=='__main__':unittest.main()
