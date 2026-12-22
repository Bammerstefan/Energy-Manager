from datetime import datetime, timezone
from pathlib import Path
import importlib, sys, types, unittest
from unittest.mock import AsyncMock, Mock, patch

package=types.ModuleType('notifications_test_components')
package.__path__=[str(Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager')]
sys.modules[package.__name__]=package
rules=importlib.import_module(package.__name__+'.notification_rules')
defaults=importlib.import_module(package.__name__+'.const').DEFAULTS
fake={}
for name in ('homeassistant','homeassistant.helpers','homeassistant.helpers.storage','homeassistant.helpers.event'):
    fake[name]=types.ModuleType(name)
fake['homeassistant.helpers.storage'].Store=Mock()
fake['homeassistant.helpers.event'].async_track_time_interval=Mock()
# Isolate HA and calculation dependencies; these have their own tests.
for name,fn in (('simulation','simulate'),('tariffs','prices_for')):
    fake[package.__name__+'.'+name]=types.ModuleType(name)
    setattr(fake[package.__name__+'.'+name],fn,Mock())
with patch.dict(sys.modules,fake):
    n=importlib.import_module(package.__name__+'.notifications')

class NotificationRulesTest(unittest.TestCase):
    def setUp(self):
        self.c={**defaults,'capacity':20,'notify_surplus':True,'notify_full_soc':True,'notify_reserve_soc':True,'notify_high_load':True,'notify_load_anomaly':True}
        self.v=dict(pv=6,load=2,feed=3,grid=0,discharge=0,soc=80)
    def test_surplus_requires_real_measurements(self):
        self.assertTrue(rules.live_conditions(self.c,self.v,1)['surplus'])
        for key,value in [('feed',None),('grid',.2),('discharge',.5),('pv',1),('soc',10),('soc',101),('discharge',None)]:
            self.assertFalse(rules.live_conditions(self.c,{**self.v,key:value},1)['surplus'])
    def test_battery_and_load(self):
        self.assertTrue(rules.live_conditions(self.c,{**self.v,'soc':99},1)['full_soc'])
        self.assertTrue(rules.live_conditions(self.c,{**self.v,'soc':9},1)['reserve_soc'])
        self.assertTrue(rules.live_conditions(self.c,{**self.v,'load':9},1)['high_load'])
        self.assertTrue(rules.live_conditions(self.c,self.v,1)['load_anomaly'])
        for b in (None,0,float('nan'),1.8):
            self.assertFalse(rules.live_conditions(self.c,self.v,b)['load_anomaly'])
        self.assertFalse(any(rules.live_conditions(defaults,self.v,1).values()))
    def test_sustained(self):
        since={}; ready=rules.sustained
        self.assertFalse(ready(since,{'surplus':True},1000,None,{'surplus':2}))
        self.assertFalse(ready(since,{'surplus':True},1060,1000,{'surplus':2}))
        self.assertEqual(ready(since,{'surplus':True},1120,1060,{'surplus':2}),{'surplus'})
        self.assertFalse(ready(since,{'surplus':True},1300,1120,{'surplus':2}))
        self.assertFalse(ready(since,{'surplus':False},1360,1300,{'surplus':2}))
    def test_persistent_cap(self):
        sent={}; delivery={}
        rules.record_delivery('surplus','day',1000,sent,delivery)
        self.assertFalse(rules.may_send('surplus','day',9000,sent,delivery))
        self.assertFalse(rules.may_send('surplus','day',1050,sent,delivery,2,30))
        self.assertTrue(rules.may_send('surplus','day',2800,sent,delivery,2,30))
        rules.record_delivery('surplus','day',2800,sent,delivery)
        self.assertFalse(rules.may_send('surplus','day',9000,sent,delivery,2,30))
        self.assertFalse(rules.may_send('surplus','next',2810,sent,delivery,2,30))
        self.assertFalse(rules.may_send('daily','day',9000,{'daily':'day'},delivery,5))
        self.assertTrue(rules.may_send('daily','next',2810,{'daily':'day'},{'daily':{'day':'day','count':1,'last':2800}},5))
    def test_quiet_and_forecast(self):
        self.assertTrue(n.allowed(23,22,6));self.assertFalse(n.allowed(12,22,6));self.assertTrue(n.allowed(0,7,7))
        c={**defaults,'notify_tomorrow':True}
        now=datetime(2026,12,22,18,tzinfo=timezone.utc)
        self.assertIn('tomorrow',n.candidates(c,now,{'2026-12-23':5},[],None,''))
        self.assertNotIn('tomorrow',n.candidates(c,now,{'2026-12-22':5},[],None,''))

class NotificationDeliveryTest(unittest.IsolatedAsyncioTestCase):
    async def test_real_send_boundary(self):
        hass=Mock()
        hass.states.get.return_value=types.SimpleNamespace(state='99',attributes={'unit_of_measurement':'%'})
        hass.services.has_service.return_value=True
        hass.services.async_call=AsyncMock()
        w=types.SimpleNamespace(c={**defaults,'timezone':'UTC','capacity':20,'notify_service':'notify.test','notify_enabled':True,'notify_full_soc':True,'notify_start':0,'notify_end':0},data={'stale':True})
        obj=n.Notifications(hass,types.SimpleNamespace(entry_id='test'),w)
        obj.store.async_save=AsyncMock()
        await obj.check();await obj.check()
        self.assertEqual(hass.services.async_call.await_count,1)
        self.assertEqual(obj.log[-1]['kind'],'full_soc')
        self.assertEqual(obj.store.async_save.await_count,1)
        obj.stop();obj.sent.clear();obj.delivery.clear()
        await obj.check()
        self.assertEqual(hass.services.async_call.await_count,1)
    async def test_disabled_and_failure(self):
        hass=Mock();hass.services.async_call=AsyncMock(side_effect=RuntimeError('offline'))
        hass.services.has_service.return_value=True
        hass.states.get.return_value=types.SimpleNamespace(state='99',attributes={'unit_of_measurement':'%'})
        w=types.SimpleNamespace(c={**defaults,'timezone':'UTC','capacity':20,'notify_service':'notify.test','notify_full_soc':True,'notify_start':0,'notify_end':0},data={'stale':True})
        obj=n.Notifications(hass,types.SimpleNamespace(entry_id='test2'),w)
        await obj.check();self.assertEqual(hass.services.async_call.await_count,0)
        w.c['notify_enabled']=True
        await obj.tick(None);await obj.tick(None)
        self.assertEqual(hass.services.async_call.await_count,1)
        self.assertEqual(obj.log,[]);self.assertEqual(obj.delivery,{})
        self.assertIn('offline',obj.error)
