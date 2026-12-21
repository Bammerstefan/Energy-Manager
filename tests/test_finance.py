"""Finance analytics tests, independent of Home Assistant."""
import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
p=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/finance.py'
spec=importlib.util.spec_from_file_location('finance',p)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

class FinanceTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,21,12,30,tzinfo=timezone.utc)
        self.cfg={'timezone':'Europe/Vienna','finance_reference_price':.3,'price':.25,'feed_price':.1,'finance_fixed_monthly':15,'finance_investment':10000,'finance_annual_running':100}
        self.t=int(self.now.timestamp())//3600*3600-3600
    def test_reference_signed_and_archived(self):
        h=[{'t':self.t,'grid':2,'feed':1,'cost':.4,'revenue':.05},{'t':self.t-3600,'grid':3,'feed':0,'cost':.9,'revenue':0}]
        l=[{'t':self.t,'a':4},{'t':self.t-3600,'a':1}]
        d=mod.finance([],l,h,{},self.cfg,self.now)['months'][-1]
        self.assertAlmostEqual(d['cost'],1.3)
        self.assertAlmostEqual(d['net'],1.25)
        self.assertEqual(d['avoided'],0)
        self.assertAlmostEqual(d['benefit'],.1)
        self.assertEqual(d['reference_hours'],2)
    def test_no_historical_prices_invented_and_matched(self):
        h=[{'t':self.t,'grid':1,'cost':.2},{'t':self.t-3600,'feed':1,'revenue':.12}]
        d=mod.finance([],[],h,{self.t:{'grid':1,'feed':1,'load':2}},self.cfg,self.now)['months'][-1]
        self.assertEqual(d['counts']['cost'],1)
        self.assertEqual(d['counts']['revenue'],1)
        self.assertNotIn('net',d)
        self.assertEqual(d['reference_hours'],1)
        self.assertEqual(d['benefit'],.4)
    def test_full_month_projection(self):
        tz=ZoneInfo(self.cfg['timezone'])
        local=self.now.astimezone(tz)
        start=int(datetime(local.year,local.month,1,tzinfo=tz).timestamp())
        cutoff=int(datetime(local.year,local.month,local.day,tzinfo=tz).timestamp())
        rows=[{'t':t,'grid':1,'feed':.5,'cost':.2,'revenue':.05} for t in range(start,cutoff,3600)]
        result=mod.finance([],[],rows,{},self.cfg,self.now)
        e=result['estimate'];self.assertEqual(e['mode'],'archive');self.assertEqual(e['days'],20)
        self.assertAlmostEqual(e['bill'],31*24*.2+15)
        self.assertAlmostEqual(e['revenue'],31*24*.05)
        partial=mod.finance([],[],rows[:24*5],{},self.cfg,self.now)['estimate']
        self.assertNotIn('mode',partial)
        recorder={r['t']:{'grid':1,'feed':.5} for r in rows}
        e=mod.finance([],[],[],recorder,self.cfg,self.now)['estimate']
        self.assertEqual(e['mode'],'reference')
        self.assertAlmostEqual(e['bill'],31*24*.3+15)
    def test_counter_consecutive_and_units(self):
        t=self.t
        rec={'sensor.a':[{'start':(t-3600)*1000,'sum':1000},{'start':t*1000,'sum':1400},{'start':(t+7200)*1000,'sum':1600}]}
        res=mod.counter_rows(rec,{'grid':('sensor.a','Wh')},t,t+10800)
        self.assertEqual(res,{t:{'grid':.4}})
    def test_payback_only_complete_year(self):
        tz=ZoneInfo(self.cfg['timezone']); a=int(datetime(2025,12,1,tzinfo=tz).timestamp());b=int(datetime(2026,12,1,tzinfo=tz).timestamp())
        recorder={t:{'grid':1,'feed':.5,'load':2} for t in range(a,b,3600)}
        p=mod.finance([],[],[],recorder,self.cfg,self.now)['payback']
        self.assertEqual(p['matched'],p['expected'])
        self.assertAlmostEqual(p['annual_benefit'],len(recorder)*.35,places=2)
        self.assertAlmostEqual(p['years'],round(10000/(len(recorder)*.35-100),2))
        del recorder[a]
        p=mod.finance([],[],[],recorder,self.cfg,self.now)['payback']
        self.assertNotIn('years',p)
    def test_empty_and_zero(self):
        d=mod.finance([],[],[],{},self.cfg,self.now)
        self.assertNotIn('cost',d['months'][-1])
        self.assertNotIn('mode',d['estimate'])
        d=mod.finance([],[],[],{self.t:{'grid':0,'feed':0,'load':0}},self.cfg,self.now)
        self.assertEqual(d['months'][-1]['net'],0)

if __name__=='__main__':unittest.main()
