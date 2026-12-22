"""Overview request must avoid planning, diagnosis and learning evaluation."""
import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest

class WeatherScopeTests(unittest.IsolatedAsyncioTestCase):
    async def test_overview_does_not_run_detail_calculations(self):
        src = Path(__file__).resolve().parents[1] / 'custom_components/bamlabs_energy_manager/__init__.py'
        node = next(n for n in ast.parse(src.read_text()).body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'ws_weather')
        node.decorator_list = []
        calls = []
        async def predict(w):
            return {'hour': {}}, {'day': 42}, {}, {}
        def seasonal(pv, load, history, config):
            calls.append(config)
            return {'season': {'mode': 'winter'}}
        async def executor(fn, *args):
            return fn(*args)
        # No definitions for heavy full-scope computations: an accidental call fails this test.
        env = dict(DOMAIN='manager', datetime=datetime, timezone=timezone,
                   refresh_prediction=predict, simulate=lambda *a: {'rows': []},
                   prices_for=lambda *a: {}, analytics=seasonal)
        exec(compile(ast.Module(body=[node],type_ignores=[]), str(src), 'exec'),env)
        cfg = {'soc':'sensor.soc', 'season_enabled':False, 'goals_enabled':False, 'comparison_enabled':True}
        w = SimpleNamespace(learning=SimpleNamespace(summary=lambda: {'factors':{}},data={'rows':[]}),
                            consumption=SimpleNamespace(summary=lambda:{'hourly':{}},data={'rows':[]}),
                            history=SimpleNamespace(rows=[]),data={'days':{'day':40}},c=cfg)
        hass = SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda _: [SimpleNamespace(entry_id='entry')]),
                               data={'manager':{'entry':w}},states=SimpleNamespace(get=lambda _: None),
                               async_add_executor_job=executor)
        outputs=[]
        connection = SimpleNamespace(send_result=lambda _,value: outputs.append(value))
        await env['ws_weather'](hass,connection,{'id':1,'scope':'overview'})
        self.assertEqual(outputs[0]['smart_days'],{'day':42})
        self.assertEqual(outputs[0]['simulation'],{'rows':[]})
        self.assertEqual(outputs[0]['seasonal'],{})
        self.assertEqual(calls,[])
        cfg['season_enabled']=True
        await env['ws_weather'](hass,connection,{'id':2,'scope':'overview'})
        self.assertEqual(outputs[1]['seasonal']['season']['mode'],'winter')
        self.assertFalse(calls[0]['comparison_enabled'])
        self.assertTrue(cfg['comparison_enabled'])

    async def test_cockpit_only_on_requested_scope_and_enabled(self):
        src=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/__init__.py'
        node=next(n for n in ast.parse(src.read_text()).body if isinstance(n,ast.AsyncFunctionDef) and n.name=='ws_weather')
        node.decorator_list=[]
        calls=[]
        async def predict(w):return {'hour':{}},{'day':42},{},{}
        async def executor(fn,*args):return fn(*args)
        def advice(*args):
            calls.append(args[6])
            return {'status':'ready'}
        env=dict(DOMAIN='manager',datetime=datetime,timezone=timezone,refresh_prediction=predict,simulate=lambda *a:{'rows':[]},prices_for=lambda *a:{},daily_cockpit=advice)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),'exec'),env)
        cfg={'soc':'sensor.soc','hidden_sections':[]}
        state=SimpleNamespace(state='70',attributes={'unit_of_measurement':'%'})
        w=SimpleNamespace(c=cfg,data={},learning=SimpleNamespace(summary=lambda:{'factors':{}}),consumption=SimpleNamespace(summary=lambda:{'hourly':{}}),confidence=SimpleNamespace(summary=lambda *a:{}))
        hass=SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda _: [SimpleNamespace(entry_id='entry')]),data={'manager':{'entry':w}},states=SimpleNamespace(get=lambda _:state),async_add_executor_job=executor)
        output=[]
        connection=SimpleNamespace(send_result=lambda _,value:output.append(value))
        await env['ws_weather'](hass,connection,{'id':1,'scope':'overview'})
        self.assertNotIn('daily_cockpit',output[-1])
        await env['ws_weather'](hass,connection,{'id':2,'scope':'overview_cockpit'})
        self.assertEqual(output[-1]['daily_cockpit']['status'],'ready')
        self.assertEqual(calls,[70.0])
        state.attributes['unit_of_measurement']='kWh'
        await env['ws_weather'](hass,connection,{'id':3,'scope':'overview_cockpit'})
        self.assertEqual(calls,[70.0,None])
        cfg['hidden_sections']=['Tagescockpit']
        await env['ws_weather'](hass,connection,{'id':4,'scope':'overview_cockpit'})
        self.assertNotIn('daily_cockpit',output[-1])
        self.assertEqual(len(calls),2)
