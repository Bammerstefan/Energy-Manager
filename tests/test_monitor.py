import importlib.util
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/monitor.py'
spec=importlib.util.spec_from_file_location('monitor',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,tzinfo=timezone.utc)
    def inspect(self, value='100',unit='W',age=0,key='pv',units=m.POWER,normal=''):
        state=SimpleNamespace(state=value,attributes={'unit_of_measurement':unit},last_reported=self.now-timedelta(minutes=age) if age is not None else None)
        return m.inspect_sensor(key,'Test',units,'sensor.test',lambda _:state,self.now,15,normal)
    def test_sensor_validation(self):
        self.assertEqual(self.inspect('0')['level'],'ok')
        for v in ('unknown','unavailable','nan','inf','text','-4'):
            self.assertEqual(self.inspect(v)['level'],'warning')
        self.assertEqual(self.inspect(unit='kWh')['level'],'warning')
        self.assertEqual(self.inspect('101','%',key='soc',units=('%',))['level'],'warning')
        self.assertEqual(m.inspect_sensor('pv','PV',m.POWER,'',lambda _:None,self.now)['level'],'missing')
        self.assertEqual(m.inspect_sensor('pv','PV',m.POWER,'sensor.missing',lambda _:None,self.now)['level'],'warning')
    def test_report_age(self):
        self.assertEqual(self.inspect(age=16)['level'],'notice')
        self.assertEqual(self.inspect(age=None)['level'],'ok')
        self.assertEqual(self.inspect(unit='kWh',units=m.ENERGY,age=999)['level'],'ok')
    def test_status(self):
        self.assertEqual(self.inspect('Normal',units=None,normal='normal')['level'],'ok')
        self.assertEqual(self.inspect('Fault',units=None,normal='normal')['level'],'warning')
        self.assertEqual(self.inspect('Fault',units=None)['level'],'notice')
    def test_reserve_and_missing(self):
        cfg={'soc':'sensor.soc','reserve':20}
        s=SimpleNamespace(state='10',attributes={'unit_of_measurement':'%'})
        d=m.live_monitor(cfg,lambda _:s,self.now)
        self.assertTrue(d['below_reserve'])
        self.assertEqual(d['soc'],10)
        self.assertIsNone(m.live_monitor(cfg,lambda _:None,self.now)['soc'])
    def test_trend_and_coverage(self):
        rows=[]
        for offset in range(1,36):
            for h in range(9,15):
                t=(self.now-timedelta(days=offset)).replace(hour=h).timestamp()
                rows.append(dict(t=t,p=2,a=1 if offset<=7 else 2,cloud=10))
        rows.extend([dict(t=self.now.timestamp(),p=2,a=0,cloud=0),rows[0],dict(t=rows[0]['t']+1800,p=2,a=0,cloud=0)])
        r=m.pv_monitor(rows,self.now,'Europe/Vienna',25)
        self.assertEqual(r['recent']['hours'],42)
        self.assertEqual(r['prior']['hours'],168)
        self.assertEqual(r['change'],-50)
        self.assertTrue(r['warning'])
        self.assertEqual(len(r['days']),7)
        self.assertEqual(r['days'][-1]['actual'],6)
        self.assertIsNone(m.pv_monitor(rows[:6],self.now,'Europe/Vienna',25)['change'])
        self.assertIsNone(m.pv_monitor([],self.now,'Europe/Vienna',25)['days'][0]['actual'])
