import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager'
def load_file(name):
    spec=importlib.util.spec_from_file_location(name,base/(name+'.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
r=load_file('reports');f=load_file('finance')
class ReportTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,30,tzinfo=timezone.utc)
        self.t=int(self.now.timestamp())//3600*3600-3600
    def test_recorder_and_reference_without_archive(self):
        rows=r.report([],[],[],'Europe/Vienna','month',self.now,{self.t:{'grid':2,'feed':1,'load':4,'pv':3}},.3,.1)
        x=rows[0];self.assertEqual(x['grid'],2);self.assertEqual(x['reference_cost'],.6)
        self.assertEqual(x['reference_revenue'],.1);self.assertEqual(x['autarky'],50)
        self.assertNotIn('cost',x);self.assertEqual(x['counts']['reference_cost'],1)
    def test_archive_pair_and_no_double_count(self):
        x=r.report([],[],[{'t':self.t,'grid':3,'cost':.4}],'Europe/Vienna','day',self.now,{self.t:{'grid':2,'feed':1},self.t-3600:{'grid':4}},.3,.1)[0]
        self.assertEqual(x['grid'],7);self.assertEqual(x['cost'],.4)
        self.assertEqual(x['reference_cost'],2.1);self.assertEqual(x['counts']['cost'],1)
    def test_partial_year_scenario(self):
        from zoneinfo import ZoneInfo
        z=ZoneInfo('Europe/Vienna');a=int(datetime(2025,12,1,tzinfo=z).timestamp())
        cfg={'timezone':'Europe/Vienna','finance_reference_price':.3,'feed_price':.1,'finance_investment':30000,'finance_annual_running':100}
        rows={t:{'grid':1,'load':2,'feed':1} for t in range(a,a+3815*3600,3600)}
        p=f.finance([],[],[],rows,cfg,self.now)['payback']
        self.assertEqual(p['matched'],3815);self.assertEqual(p['observed_benefit'],1526)
        self.assertEqual(p['scenario_benefit'],3504);self.assertEqual(p['scenario_net'],3404)
        self.assertNotIn('annual_benefit',p);self.assertNotIn('years',p)
        self.assertAlmostEqual(p['scenario_years'],8.81)
        p=f.finance([],[],[],dict(list(rows.items())[:100]),cfg,self.now)['payback']
        self.assertNotIn('scenario_years',p);self.assertEqual(p['observed_benefit'],40)
