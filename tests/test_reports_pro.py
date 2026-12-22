from datetime import datetime, timezone
from pathlib import Path
import importlib.util, unittest
spec=importlib.util.spec_from_file_location('reports_pro',Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/reports.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class ReportsProTest(unittest.TestCase):
    def test_week_iso_and_dst(self):
        for label,hours in [('2026-03-29',23),('2026-10-25',25)]:
            s,e=r.period_window(label,'day','Europe/Vienna')
            self.assertEqual((e-s)//3600,hours)
        self.assertEqual(r.period_label(datetime(2027,1,1),'week'),'2026-W53')
        a,b=r.period_window('2026-W53','week','Europe/Vienna')
        self.assertEqual((b-a)//3600,168)
        with self.assertRaises(ValueError):r.period_window('2026-W00','week','Europe/Vienna')
    def test_partial_compare_equal_hours(self):
        z='Europe/Vienna';s,e=r.period_window('2026-12-22','day',z)
        ps,_=r.period_window('2026-12-21','day',z)
        rows={t:{'pv':2,'load':3,'grid':1,'feed':1} for t in range(s,s+3*3600,3600)}
        rows.update({t:{'pv':1,'load':4,'grid':2,'feed':0} for t in range(ps,ps+24*3600,3600)})
        now=datetime.fromtimestamp(s+3*3600+100,timezone.utc)
        data=r.report([],[],[],z,'day',now,rows,.3,.1,True)
        x=data[0];self.assertEqual(x['label'],'2026-12-22')
        self.assertEqual(x['expected'],3);self.assertEqual(x['total_hours'],24)
        self.assertEqual(x['pv'],6);self.assertEqual(x['prior']['pv'],3)
        self.assertEqual(x['prior']['expected'],3);self.assertEqual(data[1]['pv'],24)
        self.assertNotIn('prior',x['prior'])
    def test_month_empty_and_no_false_data(self):
        now=datetime(2026,12,22,12,tzinfo=timezone.utc)
        rows=r.report([],[],[],'Europe/Vienna','month',now,pro=True)
        self.assertEqual(rows[0]['label'],'2026-12');self.assertEqual(rows[0]['counts'],{})
        self.assertNotIn('pv',rows[0]);self.assertEqual(rows[0]['prior']['label'],'2026-11')
    def test_historical_month_uses_full_prior(self):
        z='Europe/Vienna';s,e=r.period_window('2026-11','month',z);ps,pe=r.period_window('2026-10','month',z)
        now=datetime(2026,12,22,12,tzinfo=timezone.utc)
        rows=r.report([],[],[],z,'month',now,{s:{'pv':4},ps:{'pv':7}},pro=True)
        x=next(x for x in rows if x['label']=='2026-11')
        self.assertEqual(x['expected'],(e-s)//3600);self.assertEqual(x['prior']['expected'],(pe-ps)//3600)
        self.assertEqual(x['prior']['pv'],7)
    def test_consumer_units_gaps_reset(self):
        a=1760000400;a-=a%3600
        devices=[{'name':'Trockner','sensor':'sensor.wh','unit':'Wh'},{'name':'PC','sensor':'sensor.kwh','unit':'kWh'}]
        def stat(t,v):return {'start':t*1000,'sum':v}
        stats={'sensor.wh':[stat(a-3600,100),stat(a,1100),stat(a+3600,2100),stat(a+7200,10),stat(a+10800,1010)],'sensor.kwh':[stat(a-3600,1),stat(a,2),stat(a+7200,4),stat(a+10800,5)]}
        x,y=r.consumer_totals(stats,devices,a,a+14400)
        self.assertEqual((x['hours'],x['expected'],x['kwh']),(3,4,3))
        self.assertEqual((y['hours'],y['kwh']),(2,2))
