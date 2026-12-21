import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'custom_components/bamlabs_energy_manager/battery_outlook.py'
spec = importlib.util.spec_from_file_location('battery_outlook', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
outlook = module.outlook


class BatteryTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 12, 30, tzinfo=timezone.utc)
        self.start = int(self.now.timestamp()) // 3600 * 3600 + 3600
        self.cfg = dict(capacity=20, reserve=10, storage_max_soc=100, battery_power=5,
                        battery_efficiency=1, timezone='Europe/Vienna')

    def inputs(self, pv, load, n=72):
        keys = [str(self.start + i * 3600) for i in range(n)]
        return {k: {'smart': pv} for k in keys}, {k: load for k in keys}

    def run_model(self, pv, load, soc, **kw):
        h, l = self.inputs(pv, load)
        return outlook(h, l, {}, self.cfg, soc, self.now, **kw)

    def test_partial_hour_and_reserve(self):
        r = self.run_model(0, 4, 20)
        self.assertEqual(r['rows'][1]['soc'], 10)
        self.assertEqual(r['events']['reserve'], self.start)
        self.assertEqual(r['events']['grid'], self.start)
        self.assertEqual(r['rows'][1]['grid'], 0)
        self.assertEqual(r['rows'][2]['grid'], 4)

    def test_full_time_interpolation_and_charge_cap(self):
        r = self.run_model(10, 0, 95)
        self.assertEqual(r['events']['full'], int(self.now.timestamp()) + 720)
        self.assertEqual(r['rows'][1]['soc'], 100)
        self.assertIsNone(r['events']['reserve'])
        self.assertTrue(all(x['soc'] <= 100 for x in r['rows']))

    def test_below_reserve_not_artificially_raised(self):
        r = self.run_model(0, 1, 5)
        self.assertEqual(r['rows'][1]['soc'], 5)
        self.assertEqual(r['events']['reserve'], int(self.now.timestamp()))

    def test_power_and_efficiency(self):
        self.cfg['battery_efficiency'] = .81
        r = self.run_model(0, 8, 100)
        self.assertEqual(r['events']['grid'], int(self.now.timestamp()))
        self.assertAlmostEqual(r['rows'][1]['soc'], 86.11, places=2)
        self.assertEqual(r['rows'][1]['grid'], 1.5)
        self.assertTrue(r['target']['power_limited'])

    def test_gap_and_stale(self):
        h, l = self.inputs(0, 1)
        del l[str(self.start+3600)]
        r = outlook(h,l,{},self.cfg,60,self.now)
        self.assertEqual(len(r['rows']),2)
        self.assertIn('Prognoselücke',r['reason'])
        self.assertEqual(r['covered_until'],self.start)
        self.assertEqual(outlook(h,l,{},self.cfg,60,self.now,True)['rows'],[])
        self.assertEqual(outlook(h,l,{},self.cfg,None,self.now)['rows'],[])

    def test_target_and_switches(self):
        # 24 h at 0.5 kWh/h; 2 kWh reserve plus 12 kWh usable.
        r = self.run_model(0,.5,90)
        self.assertEqual(r['target']['soc'],70)
        self.assertFalse(r['target']['capacity_limited'])
        self.assertIsNotNone(r['target']['projected'])
        r = self.run_model(1,.5,50,forecast_enabled=False)
        self.assertEqual(r['rows'],[])
        self.assertEqual(r['target']['soc'],10)
        r = self.run_model(1,.5,50,reserve_enabled=False)
        self.assertNotIn('target',r)

    def test_cautious_and_dst(self):
        r = self.run_model(4,4,50)
        self.assertLess(r['rows'][1]['cautious_soc'],r['rows'][1]['soc'])
        self.now = datetime(2026,10,24,12,30,tzinfo=timezone.utc)
        self.start = int(self.now.timestamp()) // 3600 * 3600 + 3600
        r = self.run_model(1,1,80)
        self.assertEqual(r['target']['hours'],25)


if __name__ == '__main__':
    unittest.main()
