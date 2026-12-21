"""Pure Python validation (no Home Assistant installation necessary)."""
import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

path = Path(__file__).resolve().parents[1] / 'custom_components/bamlabs_energy_manager/learning_analysis.py'
spec = importlib.util.spec_from_file_location('learning_analysis', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
analyze = module.analyze


class LearningAnalysisTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 12, 30, tzinfo=timezone.utc)
        self.tz = ZoneInfo('Europe/Vienna')

    def test_matched_comparison_and_missing_days(self):
        t = int((self.now - timedelta(days=2)).timestamp()) // 3600 * 3600
        pv = [
            {'t': t, 'p': 4, 'smart': 3, 'a': 2},
            {'t': t + 3600, 'p': 5, 'smart': 4, 'a': 4},
            {'t': t + 7200, 'p': 5, 'a': 4},
            {'t': t + 10800, 'p': .1, 'smart': .1, 'a': 1},
            {'t': t + 14400, 'p': 2, 'smart': float('nan'), 'a': 2},
            {'t': t, 'p': 4, 'smart': 3, 'a': 2}, # duplicate
            {'t': int(self.now.timestamp()) // 3600 * 3600, 'p': 2, 'smart': 2, 'a': 2},
        ]
        data = analyze(pv, [], str(self.tz), self.now)
        p = data['periods']['7']['pv']
        self.assertEqual(p['hours'], 2)
        self.assertEqual(data['pv']['training_hours'], 4)
        self.assertEqual(data['pv']['learning_days'], 1)
        self.assertEqual(p['raw_wape'], 50)
        self.assertEqual(p['learned_wape'], 16.67)
        self.assertEqual(p['improvement'], 66.67)
        self.assertEqual(p['learned_score'], 83.33)
        self.assertEqual(len(p['daily']), 7)
        self.assertIsNone(p['daily'][0]['actual'])
        self.assertEqual([r['actual'] for r in p['daily'] if r['actual'] is not None], [6])

    def test_zero_and_worse(self):
        t = int(self.now.timestamp()) // 3600 * 3600 - 3600
        p = analyze([{'t': t,'p': 2,'smart': 4,'a': 1}], [], 'UTC', self.now)['periods']['7']['pv']
        self.assertEqual(p['improvement'], -200)
        self.assertEqual(p['learned_score'], 0)
        p = analyze([{'t': t,'p': 2,'smart': 4,'a': 0}], [], 'UTC', self.now)['periods']['7']['pv']
        self.assertIsNone(p['learned_score'])
        self.assertIsNone(p['learned_wape'])
        p = analyze([{'t': t,'p': 2,'smart': 4,'a': 2}], [], 'UTC', self.now)['periods']['7']['pv']
        self.assertIsNone(p['improvement'])

    def test_profile_separate_and_missing(self):
        rows = []
        for i in range(1, 21):
            day = self.now.astimezone(self.tz).date() - timedelta(days=i)
            when = datetime.combine(day, datetime.min.time(), self.tz).replace(hour=8)
            rows.append({'t': int(when.timestamp()), 'a': 5 if day.weekday() < 5 else 2})
        data = analyze([], rows, str(self.tz), self.now)
        p = data['periods']['30']['load']
        self.assertEqual(p['weekday']['hours'][8]['median'], 5)
        self.assertEqual(p['weekend']['hours'][8]['median'], 2)
        self.assertIsNone(p['weekday']['hours'][9]['median'])
        self.assertEqual(p['weekday']['peak']['hour'], 8)
        self.assertEqual(p['days'], 20)

    def test_dst_repeated_hour_is_one_day(self):
        now = datetime(2026, 10, 26, 12, tzinfo=timezone.utc)
        a = datetime(2026, 10, 25, 2, tzinfo=self.tz, fold=0)
        b = a.replace(fold=1)
        self.assertNotEqual(a.timestamp(), b.timestamp())
        rows = [{'t': int(x.timestamp()), 'a': 4} for x in [a, b]]
        row = analyze([], rows, str(self.tz), now)['periods']['7']['load']['weekend']['hours'][2]
        self.assertEqual(row['days'], 1)
        self.assertIsNone(row['median'])

    def test_empty_disabled(self):
        result = analyze([], [], 'UTC', self.now, False, False)
        self.assertNotIn('pv', result)
        self.assertNotIn('load', result)
        self.assertEqual(result['periods']['7'], {})
        result = analyze([], [], 'UTC', self.now)
        self.assertEqual(result['pv']['learning_days'], 0)
        self.assertIsNone(result['periods']['30']['pv']['learned_score'])


if __name__ == '__main__':
    unittest.main()
