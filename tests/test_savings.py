import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/savings.py'
spec=importlib.util.spec_from_file_location('savings',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class SavingsTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,30,tzinfo=timezone.utc)
        self.cfg={'timezone':'Europe/Vienna','finance_reference_price':.3,'saving_week_load':400,'saving_week_cost':20,'saving_week_autarky':70}
        self.start,self.prev,self.current,self.end=m.window(self.now,self.cfg['timezone'])
        self.rows={t:{'load':1,'grid':.25,'pv':2,'feed':.5} for t in range(self.start,self.end,3600)}
    def calc(self,available=m.FIELDS,rec=None):
        return m.savings([],[],[],self.rows if rec is None else rec,self.cfg,self.now,available)
    def test_week_and_goals(self):
        r=self.calc();a=r['week']['recent'];self.assertEqual(a['load'],168);self.assertEqual(a['autarky'],75)
        self.assertEqual(a['reference_cost'],12.6);self.assertEqual(r['week']['comparison']['load'],0)
        self.assertTrue(all(g['reached'] for g in r['goals']))
        self.assertEqual(r['anomalies']['count'],0)
    def test_anomaly_night_and_missing(self):
        self.rows[self.current]['load']=4
        d=self.calc();self.assertEqual(d['anomalies']['count'],1);self.assertEqual(d['anomalies']['night'],1)
        self.assertEqual(d['anomalies']['rows'][0]['extra'],3)
        del self.rows[self.current+3600]['load']
        d=self.calc();self.assertNotIn('load',d['week']['comparison']);self.assertIsNone(d['goals'][0]['reached'])
    def test_no_data_optional(self):
        d=self.calc(rec={});self.assertIsNone(d['week']['recent']['load']);self.assertIsNone(d['goals'][0]['reached']);self.assertEqual(d['anomalies']['eligible'],0)
        self.cfg['hidden_sections']=list(m.SECTIONS)
        self.assertEqual(set(self.calc()),{'as_of','price'})
    def test_sparse_baseline_and_exclude_today(self):
        rows={self.current:{'load':100},self.end:{'load':1000}}
        d=self.calc(rec=rows)
        self.assertEqual(d['anomalies']['eligible'],0);self.assertEqual(d['week']['recent']['load'],100)
    def test_dst(self):
        now=datetime(2026,10,26,12,tzinfo=timezone.utc)
        a,b,c,d=m.window(now,'Europe/Vienna')
        self.assertEqual((d-c)//3600,169)
        r=m.savings([],[],[],{t:{'load':1} for t in range(a,d,3600)},self.cfg,now,['load'])
        self.assertEqual(r['week']['recent']['expected'],169)
        self.assertEqual(r['week']['recent']['load'],169)
