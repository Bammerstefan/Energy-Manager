from datetime import datetime, timezone
from pathlib import Path
import importlib.util
import unittest

spec=importlib.util.spec_from_file_location('forecast_review',Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager/forecast_review.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ReviewTests(unittest.TestCase):
    def row(self,day,h,p,a=None):
        return dict(day=day,horizon=h,forecast=p,actual=a)
    def test_matched_days_and_horizons(self):
        r=self.row
        rows=[r('2026-12-20',1,12,10),r('2026-12-21',1,5,8),r('2026-12-21',0,8,8),r('2026-12-20',2,14,10),r('2026-12-20',1,99,10),r('2026-12-22',1,3,3),r('2026-12-14',1,5,6),r('2026-12-19',1,2,None),r('2026-12-18',1,-1,1),r('2026-12-18',True,1,1),r('2026-12-18',1,1,float('inf'))]
        issued=[r('2026-12-19',1,2),r('2026-12-20',1,12),r('2026-12-22',1,1),r('2026-12-19',1,2)]
        result=m.review(rows,issued,'Europe/Vienna',datetime(2026,12,22,12,tzinfo=timezone.utc),7)
        self.assertEqual((result['from'],result['to']),('2026-12-15','2026-12-21'))
        h=result['horizons']['1']
        self.assertEqual((h['count'],h['pending'],h['other']),(2,1,4))
        self.assertEqual((h['forecast'],h['actual'],h['mae'],h['bias'],h['wape']),(17,18,2.5,-.5,27.78))
        self.assertEqual([x['error'] for x in h['rows']],[2,-3])
        self.assertEqual(result['horizons']['0']['mae'],0)
        self.assertEqual(result['horizons']['2']['mae'],4)
    def test_zero_and_empty_are_distinct(self):
        data=m.review([self.row('2026-12-21',0,2,0)],[],'Europe/Vienna',datetime(2026,12,22,tzinfo=timezone.utc),30)
        self.assertEqual(data['horizons']['0']['actual'],0)
        self.assertEqual(data['horizons']['0']['mae'],2)
        self.assertIsNone(data['horizons']['0']['wape'])
        self.assertIsNone(data['horizons']['1']['actual'])
        self.assertIsNone(data['horizons']['1']['mae'])
    def test_local_calendar_boundary(self):
        now=datetime(2026,10,25,23,30,tzinfo=timezone.utc)
        data=m.review([self.row('2026-10-25',1,1,1),self.row('2026-10-26',1,2,2)],[],'Europe/Vienna',now,7)
        self.assertEqual(data['to'],'2026-10-25')
        self.assertEqual(data['horizons']['1']['count'],1)
        with self.assertRaises(ValueError):m.review([],[],'UTC',now,8)
