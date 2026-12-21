import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'custom_components/bamlabs_energy_manager'
def load_file(name):
    spec=importlib.util.spec_from_file_location(name,base/(name+'.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
m=load_file('history_view');finance=load_file('finance')

class HistoryViewTest(unittest.TestCase):
    def setUp(self):
        self.t=int(datetime(2026,12,20,12,tzinfo=timezone.utc).timestamp())
    def test_recorder_fills_empty_charts_using_counters(self):
        sources={k:(k,'kWh') for k in m.FLOW_FIELDS}
        stats={k:[{'start':(self.t-3600)*1000,'sum':100},{'start':self.t*1000,'sum':101+i}] for i,k in enumerate(m.FLOW_FIELDS)}
        rows=finance.counter_rows(stats,sources,self.t,self.t+3600)
        data=m.history_view([],[],[],rows,self.t,self.t+3600,'Europe/Vienna',True)
        self.assertEqual([data[0][k] for k in m.FLOW_FIELDS],[1,2,3,4])
    def test_merge_precedence_zero_and_gap(self):
        data=m.history_view([],[],[dict(t=self.t,grid=50,feed=0,soc=25),dict(t=self.t+7200,charge=5)],{self.t:{'grid':1}},self.t,self.t+10800,'Europe/Vienna',True)
        self.assertEqual(data[0]['grid'],1)
        self.assertEqual(data[0]['feed'],0)
        self.assertNotIn('grid',data[1])
        self.assertEqual(data[2]['charge'],5)
    def test_day_aggregation_and_exclusion(self):
        data=m.history_view([dict(t=self.t,p=3,a=4)],[],[dict(t=self.t,charge=1),dict(t=self.t+3600,charge=1),dict(t=self.t+7200,charge=100)],{self.t:{'charge':2}},self.t,self.t+7200,'Europe/Vienna',False)
        self.assertEqual(data[0]['charge'],3)
        self.assertEqual(data[0]['charge_count'],2)
        self.assertEqual(data[0]['expected'],2)
        self.assertEqual(data[0]['forecast'],3)
        self.assertNotIn('feed',data[0])
