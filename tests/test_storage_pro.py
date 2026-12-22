from datetime import datetime, timezone
from pathlib import Path
import importlib.util, unittest
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/storage_pro.py'
spec=importlib.util.spec_from_file_location('storage_pro',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class StorageProTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,12,30,tzinfo=timezone.utc)
        self.start=int(self.now.timestamp())//3600*3600+3600
        self.hours={str(self.start+(i+1)*3600):{'smart':0} for i in range(72)}
        self.loads={key:.5 for key in self.hours}
        self.cfg={'timezone':'Europe/Vienna','capacity':20,'reserve':10,'storage_max_soc':100,'battery_power':5,'battery_efficiency':1,'price':.3,'feed_price':.1,'storage_wear':0,'storage_pro_season':'auto','storage_pro_winter_buffer':10,'storage_pro_summer_buffer':0,'storage_pro_transition_buffer':5}
    def run_model(self,soc=100,prices=None,stale=False,history=None):
        return m.storage_pro(self.hours,self.loads,{},history or [],self.cfg,soc,self.now,prices,stale)
    def test_72_hours_season_night(self):
        a=self.run_model()
        self.assertEqual(a['hours'],72);self.assertEqual(a['planning_reserve'],20)
        self.assertEqual(a['end_soc'],10);self.assertEqual(a['cautious_end_soc'],20)
        self.assertEqual(a['night']['hours'],12);self.assertEqual(a['night']['target_soc'],50)
        self.assertEqual(a['target24']['target_soc'],80)
        self.assertEqual(a['totals']['grid'],18);self.assertEqual(a['totals']['cautious_grid'],20)
        self.cfg['latitude']=-32;self.assertEqual(self.run_model()['season'],'summer')
    def test_gap_and_stale_cycles_independent(self):
        del self.loads[str(self.start+4*3600)]
        a=self.run_model();self.assertEqual(a['hours'],3);self.assertEqual(a['status'],'partial');self.assertIn('reason',a['target24'])
        a=self.run_model(stale=True,history=[{'t':self.start-7200,'charge':2,'discharge':1}])
        self.assertEqual(a['status'],'stale');self.assertEqual(a['cycles'][0]['charge'],2)
        self.assertEqual(self.run_model(None)['hours'],0)
    def test_capacity_power_and_below_floor(self):
        self.cfg['battery_power']=.1;self.loads={k:10 for k in self.hours}
        a=self.run_model(5)
        self.assertEqual(a['rows'][0]['soc'],5);self.assertEqual(a['rows'][0]['cautious_soc'],5)
        self.assertTrue(a['night']['power_limited'])
        self.cfg['battery_power']=10
        self.assertTrue(self.run_model()['target24']['capacity_limited'])
    def test_tariff_equal_end_and_missing_prices(self):
        self.cfg.update(capacity=10,reserve=0,storage_pro_season='summer',dynamic_tariff=True,storage_pro_tariff=True)
        self.loads={key:0 for key in self.hours};self.loads[str(self.start+7200)]=5
        a=self.run_model(0,{self.start+3600:.1,self.start+7200:.5})
        self.assertEqual(a['hours'],72);r=a['tariff']
        self.assertEqual(r['hours'],2);self.assertEqual(r['initial_soc'],0);self.assertEqual(r['end_soc'],0)
        self.assertEqual(r['gridcharge'],5);self.assertAlmostEqual(r['difference'],2)
        self.assertEqual(r['windows'][0]['start'],self.start)
        self.assertIn('reason',self.run_model(0,{self.start+7200:.5})['tariff'])
        self.cfg['storage_wear']=2
        self.assertAlmostEqual(self.run_model(0,{self.start+3600:.1,self.start+7200:.5})['tariff']['difference'],0)
    def test_cycle_coverage(self):
        history=[{'t':self.start-7200,'charge':2,'discharge':4},{'t':self.start-10800,'discharge':6},{'t':self.start-3600,'charge':100}]
        a=self.run_model(history=history)['cycles'][0]
        self.assertEqual(a['charge_hours'],1);self.assertEqual(a['discharge_hours'],2);self.assertEqual(a['matched'],1)
        self.assertEqual(a['discharge_cycles'],.5);self.assertEqual(a['throughput_cycles'],.15)
    def test_optional(self):
        self.cfg.update(storage_pro_cycles=False,storage_pro_targets=False,storage_pro_tariff=False)
        a=self.run_model();self.assertNotIn('cycles',a);self.assertNotIn('night',a);self.assertNotIn('tariff',a)
