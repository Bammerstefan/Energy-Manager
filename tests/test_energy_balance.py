import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/energy_balance.py'
spec=importlib.util.spec_from_file_location('energy_balance',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class BalanceTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,30,tzinfo=timezone.utc)
        self.cfg={'timezone':'Europe/Vienna'}
        self.dates=m.period(self.now,self.cfg['timezone'],7)
        self.a,self.b=self.dates[-1][1:]
        self.rows={t:dict(pv=2,load=2,grid=.5,feed=1,charge=.3,discharge=.2) for t in range(self.a,self.b,3600)}
    def calc(self,rec=None,pv=(),load=(),hist=(),available=m.KEYS):
        return m.balance(pv,load,hist,self.rows if rec is None else rec,self.cfg,self.now,7,available)
    def test_matched_days_and_zero(self):
        d=self.calc()
        self.assertEqual(d['balance']['autarky']['percent'],75)
        self.assertEqual(d['balance']['self_use']['percent'],50)
        self.assertEqual(d['balance']['autarky']['days'],1)
        self.assertEqual(d['balance']['storage']['charge']['kwh'],7.2)
        self.assertEqual(d['quality']['counts']['grid'],24)
        self.assertEqual(d['quality']['expected'],168)
        self.assertEqual(d['profile'][12]['grid_mean'],.5)
        for r in self.rows.values(): r['grid']=0
        self.assertEqual(self.calc()['balance']['autarky']['percent'],100)
    def test_gaps_and_unknown(self):
        del self.rows[self.a]['grid']
        d=self.calc()
        self.assertIsNone(d['balance']['autarky']['percent'])
        self.assertEqual(d['balance']['autarky']['days'],0)
        self.assertEqual(d['balance']['self_use']['percent'],50)
        self.assertEqual(d['quality']['counts']['grid'],23)
        self.assertEqual(d['profile'][0]['grid_mean'],None)
        self.assertEqual(self.calc(rec={})['balance']['daily'][-1]['pv'],None)
    def test_recorder_priority_and_validity(self):
        d=self.calc(pv=[dict(t=self.a,a=999)],hist=[dict(t=self.a,grid=99)])
        self.assertEqual(d['balance']['daily'][-1]['pv'],48)
        self.assertEqual(d['balance']['daily'][-1]['grid'],12)
        self.rows[self.a]['grid']=-1
        self.assertEqual(self.calc()['quality']['counts']['grid'],23)
        self.assertEqual(self.calc(available=['pv'])['quality']['counts']['load'],0)
        self.rows[self.a]['grid']=1000
        self.assertIsNone(self.calc()['balance']['autarky']['percent'])
    def test_dst_day(self):
        now=datetime(2026,10,26,12,tzinfo=timezone.utc)
        _,a,b=m.period(now,'Europe/Vienna',7)[-1]
        self.assertEqual((b-a)//3600,25)
        r={t:{'load':2,'grid':1} for t in range(a,b,3600)}
        d=m.balance([],[],[],r,self.cfg,now,7,m.KEYS)
        self.assertEqual(d['quality']['expected'],169)
        self.assertEqual(d['balance']['autarky']['percent'],50)
        self.assertEqual(d['profile'][2]['count'],2)
    def test_hidden_and_excludes_today(self):
        self.cfg['hidden_sections']=list(m.SECTIONS)
        self.assertNotIn('balance',self.calc())
        self.cfg['hidden_sections']=[]
        self.rows[self.b]={'grid':1000}
        self.assertEqual(self.calc()['quality']['counts']['grid'],24)
    def test_weighted_ratio(self):
        _,a,b=self.dates[-2]
        self.rows.update({t:{'load':8,'grid':6} for t in range(a,b,3600)})
        self.assertEqual(self.calc()['balance']['autarky']['percent'],35)
