from datetime import datetime, timezone
from pathlib import Path
import importlib.util, unittest, ast
from types import SimpleNamespace
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/smart_assistant.py'
spec=importlib.util.spec_from_file_location('smart_assistant',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class AssistantTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,12,30,tzinfo=timezone.utc)
        self.start=int(self.now.timestamp())//3600*3600+3600
        self.hours={str(self.start+(i+1)*3600):{'smart':5 if i<8 else 0} for i in range(48)}
        self.loads={key:1 for key in self.hours}
        self.cfg={'timezone':'Europe/Vienna','capacity':0,'reserve':10,'storage_max_soc':100,'battery_power':3,'battery_efficiency':1,'price':.3,'feed_price':.1,'assistant_margin':20,'consumers':[]}
    def run_model(self,soc=None,prices=None,stale=False,bounds=None):
        return m.assistant(self.hours,self.loads,bounds or {},self.cfg,soc,self.now,prices,stale)
    def test_complete_plan_and_no_battery(self):
        a=self.run_model();self.assertEqual(a['status'],'ready');self.assertEqual(a['hours'],48)
        self.assertEqual(a['totals']['pv'],40);self.assertEqual(a['totals']['cautious_pv'],32)
        self.assertEqual(a['totals']['grid'],40);self.assertEqual(a['totals']['feed'],32)
        self.assertEqual(a['totals']['cost'],8.8);self.assertIsNone(a['totals']['soc'])
        self.assertEqual(sum(d['hours'] for d in a['days']),48);self.assertEqual(a['covered_until'],self.start+48*3600)
    def test_gap_and_stale(self):
        del self.loads[str(self.start+4*3600)]
        a=self.run_model();self.assertEqual(a['status'],'partial');self.assertEqual(a['hours'],3)
        self.assertEqual(self.run_model(stale=True)['status'],'stale')
        self.hours={};self.assertEqual(self.run_model()['hours'],0)
    def test_battery_and_reserve(self):
        self.cfg.update(capacity=10,reserve=20,storage_max_soc=80,battery_power=2)
        a=self.run_model(20);self.assertEqual(a['status'],'ready')
        self.assertTrue(all(20-1e-8<=r['cautious_soc']<=80+1e-8 for r in a['rows']))
        self.assertTrue(any(x['kind']=='reserve' for x in a['alerts']))
        self.assertEqual(self.run_model(110)['hours'],0)
        self.assertEqual(self.run_model(None)['hours'],0)
        self.cfg['battery_power']=0;self.assertEqual(self.run_model(50)['totals']['soc'],50)
    def test_tariff_gap_does_not_stop_energy(self):
        self.cfg['dynamic_tariff']=True
        a=self.run_model(prices={self.start+3600:.2})
        self.assertEqual(a['hours'],48);self.assertEqual(a['totals']['priced_hours'],1);self.assertIsNone(a['totals']['cost'])
    def test_unique_pv_reservation_and_flags(self):
        self.cfg['consumers']=[{'entity':'switch.heater','name':'Heizung','flexible':True,'kw':2,'minutes':60,'priority':1},
            {'entity':'switch.dryer','name':'Trockner','flexible':True,'kw':2,'minutes':120,'priority':2},
            {'entity':'switch.washer','name':'Waschmaschine','flexible':True,'kw':2,'minutes':120,'priority':3}]
        self.cfg['heater']='switch.heater'
        a=self.run_model();self.assertEqual(len(a['devices']),2)
        x,y=a['devices'];self.assertEqual(x['mode'],'pv');self.assertGreaterEqual(y['start'],x['end'])
        self.cfg.update(assistant_devices=False,assistant_alerts=False,assistant_costs=False)
        a=self.run_model();self.assertEqual(a['devices'],[]);self.assertEqual(a['alerts'],[]);self.assertIsNone(a['totals']['cost'])
    def test_tariff_alternative_and_time_window(self):
        self.hours={k:{'smart':0} for k in self.hours}
        self.cfg.update(dynamic_tariff=True,consumers=[{'entity':'switch.pc','name':'PC','flexible':True,'kw':1,'minutes':60,'start_hour':14,'end_hour':16}])
        prices={int(k):.5 for k in self.hours};prices[self.start+3600*2]=.1
        a=self.run_model(prices=prices);x=a['devices'][0]
        self.assertEqual(x['mode'],'tariff');self.assertAlmostEqual(x['difference'],.4)
        prices.pop(self.start+3600)
        self.assertNotIn('mode',self.run_model(prices=prices)['devices'][0])

class AssistantScopeTest(unittest.IsolatedAsyncioTestCase):
    async def test_only_requested_and_enabled(self):
        path=p.parent/'__init__.py';node=next(n for n in ast.parse(path.read_text()).body if isinstance(n,ast.AsyncFunctionDef) and n.name=='ws_weather');node.decorator_list=[]
        calls=[]
        async def predict(w):return {},{},None,None
        async def executor(fn,*args):return fn(*args)
        def model(*args):calls.append(args);return {'hours':48}
        env=dict(DOMAIN='manager',datetime=datetime,timezone=timezone,refresh_prediction=predict,simulate=lambda *a:{},prices_for=lambda *a:None,assistant=model)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
        cfg={'soc':'sensor.soc','capacity':20,'assistant_enabled':True,'hidden_sections':['Tagescockpit']}
        w=SimpleNamespace(c=cfg,data={},learning=SimpleNamespace(summary=lambda:{'factors':{}}),consumption=SimpleNamespace(summary=lambda:{'hourly':{}}),confidence=SimpleNamespace(summary=lambda *a:{}))
        hass=SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda _: [SimpleNamespace(entry_id='entry')]),data={'manager':{'entry':w}},states=SimpleNamespace(get=lambda _:SimpleNamespace(state='80',attributes={'unit_of_measurement':'%'})),async_add_executor_job=executor)
        out=[];connection=SimpleNamespace(send_result=lambda _,value:out.append(value))
        await env['ws_weather'](hass,connection,{'id':1,'scope':'overview'})
        self.assertEqual(calls,[]);self.assertNotIn('assistant',out[-1])
        await env['ws_weather'](hass,connection,{'id':1,'scope':'assistant'})
        self.assertEqual(len(calls),1);self.assertEqual(out[-1]['assistant']['hours'],48)
        cfg['assistant_enabled']=False
        await env['ws_weather'](hass,connection,{'id':1,'scope':'assistant'})
        self.assertEqual(len(calls),1);self.assertNotIn('assistant',out[-1])
