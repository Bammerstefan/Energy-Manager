from datetime import datetime, timezone
from pathlib import Path
import importlib, sys, types, unittest

package=types.ModuleType('cockpit_test_components')
package.__path__=[str(Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager')]
sys.modules[package.__name__]=package
daily=importlib.import_module(package.__name__+'.daily_cockpit').daily_cockpit

class DailyCockpitTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,12,30,tzinfo=timezone.utc)
        self.start=int(self.now.timestamp())//3600*3600+3600
        self.cfg=dict(timezone='Europe/Vienna',capacity=20,reserve=10,battery_power=5,battery_efficiency=1,storage_max_soc=100,price=.3,consumers=[
            dict(name='Dryer',entity='switch.dryer',kw=1,minutes=60,flexible=True),
            dict(name='Fixed',entity='switch.fixed',kw=1,minutes=60,flexible=False),
            dict(name='Heating',entity='switch.heat',kw=1,minutes=60,flexible=True)],heater='switch.heat')
        self.hours={str(self.start+i*3600):{'smart':4 if i<4 else 0} for i in range(24)}
        self.loads={key:1 for key in self.hours}
        self.days={'2026-12-22':12}
        self.sim={'rows':[dict(t=self.start+i*3600,pv=4,load=1,feed=3,soc=90,price=.3) for i in range(1,5)]}
    def run_model(self,soc=80,stale=False):
        return daily(self.hours,self.days,self.loads,{},self.sim,self.cfg,soc,self.now,stale)
    def test_partial_plan_and_night(self):
        r=self.run_model()
        self.assertEqual(r['status'],'partial')
        self.assertEqual(r['hours'],4)
        self.assertEqual(r['pv_today'],12)
        self.assertEqual([x['entity'] for x in r['plan']],['switch.dryer'])
        self.assertEqual(r['plan'][0]['start'],self.start)
        self.assertEqual(r['night']['status'],'ready')
        self.assertGreaterEqual(r['night']['grid'],0)
        self.assertLessEqual(r['night']['soc'],100)
    def test_gap_never_joined(self):
        del self.sim['rows'][1]
        r=self.run_model()
        self.assertEqual(r['hours'],1)
        self.cfg['consumers'][0]['minutes']=120
        r=self.run_model()
        self.assertNotIn('start',r['plan'][0])
    def test_stale_and_wrong_soc(self):
        r=self.run_model(stale=True);self.assertEqual(r['status'],'stale');self.assertIsNone(r['pv_today']);self.assertEqual(r['plan'],[])
        r=self.run_model(soc=None);self.assertEqual(r['status'],'missing');self.assertEqual(r['plan'],[]);self.assertEqual(r['night']['status'],'unavailable')
        self.assertEqual(self.run_model(soc=105)['plan'],[])
    def test_incomplete_night_and_no_storage(self):
        self.hours={k:v for k,v in self.hours.items() if int(k)<self.start+4*3600}
        self.loads={k:1 for k in self.hours}
        self.assertEqual(self.run_model()['night']['status'],'unavailable')
        self.cfg['capacity']=0
        self.assertEqual(self.run_model(soc=None)['night']['status'],'no_battery')
    def test_conservative_margin(self):
        self.sim['rows'][0]['feed']=1
        self.sim['rows']=self.sim['rows'][:1]
        self.assertNotIn('start',self.run_model()['plan'][0])
