# SPDX-License-Identifier: MIT
import copy
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_site import build, expand_year


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.years = build()
        cls.days = {row['date']: row for value in cls.years.values() for row in value['days']}

    def test_complete_years(self):
        self.assertEqual(list(range(2021, 2028)), sorted(map(int, self.years)))
        self.assertEqual(2556, len(self.days))
        for year, payload in self.years.items():
            with self.subTest(year=year):
                self.assertTrue(payload['complete'])
                self.assertEqual(f'{year}-01-01', payload['days'][0]['date'])
                self.assertEqual(f'{year}-12-31', payload['days'][-1]['date'])

    def test_makeup_weekends(self):
        for day in ['2021-09-18', '2022-01-29', '2022-10-09', '2023-01-28',
                    '2024-02-18', '2025-01-26', '2026-01-04', '2027-01-31']:
            with self.subTest(day=day):
                self.assertTrue(self.days[day]['isWorkday'])
                self.assertEqual('makeup_workday', self.days[day]['type'])

    def test_holidays_and_long_breaks(self):
        for year in self.years:
            for suffix in ['01-01', '10-01']:
                self.assertFalse(self.days[f'{year}-{suffix}']['isWorkday'])
        self.assertFalse(self.days['2026-02-23']['isWorkday'])
        self.assertTrue(self.days['2026-02-24']['isWorkday'])
        self.assertTrue(self.days['2027-02-14']['isWorkday'])

    def test_new_year_schedule_crosses_source_years(self):
        self.assertEqual('holiday', self.days['2022-12-31']['type'])
        self.assertEqual('元旦', self.days['2022-12-31']['name'])
        # The 2024 notice leaves the preceding ordinary weekend implicit.
        self.assertFalse(self.days['2023-12-30']['isWorkday'])
        self.assertFalse(self.days['2023-12-31']['isWorkday'])

    def test_leap_day_and_internal_consistency(self):
        self.assertTrue(self.days['2024-02-29']['isWorkday'])
        for key, row in self.days.items():
            self.assertEqual(date.fromisoformat(key).isoweekday(), row['weekday'])
            self.assertNotEqual(row['isWorkday'], row['isOffDay'])

    def test_manifest_hashes(self):
        manifest = json.loads((ROOT / 'index.json').read_text(encoding='utf-8'))
        for year, entry in manifest['years'].items():
            path = ROOT / entry['json']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry['sha256'])
            self.assertEqual(int(year), json.loads(path.read_text(encoding='utf-8'))['year'])

    def test_bad_snapshot_is_rejected(self):
        source = json.loads((ROOT / 'sources/2026.json').read_text(encoding='utf-8'))
        snapshot = json.loads((ROOT / 'sources/snapshot.json').read_text(encoding='utf-8'))
        duplicate = copy.deepcopy(source)
        duplicate['days'].append(duplicate['days'][0])
        with self.assertRaises(ValueError):
            expand_year(duplicate, snapshot)
        empty = copy.deepcopy(source)
        empty['days'] = []
        with self.assertRaises(ValueError):
            expand_year(empty, snapshot)


if __name__ == '__main__':
    unittest.main()
