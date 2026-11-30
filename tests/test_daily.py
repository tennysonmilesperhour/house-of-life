import datetime
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from archive import context
from comparisons import CASES, ESOTERIC, SOURCES, matching_cases
from daily import DAYS, page
from guide import LESSONS, answer

class DailyTest(unittest.TestCase):
    def test_cycle_and_recording_exceptions(self):
        self.assertEqual(list(DAYS),list(range(1,366)))
        seen=[]
        for day,row in DAYS.items():
            self.assertEqual(row['Date'],str(datetime.date(2020,8,4)+datetime.timedelta(days=day-1)))
            self.assertTrue(row['Read'].startswith('https://'))
            seen.extend(row[k] for k in ('Recording','Second recording') if row[k])
            self.assertTrue(all(lesson in LESSONS for lesson in row['Lessons'].split()))
        self.assertEqual(len(seen),365)
        self.assertEqual(len(set(seen)),365)
        self.assertEqual([d for d,r in DAYS.items() if not r['Recording']],[337])
        self.assertEqual([d for d,r in DAYS.items() if r['Second recording']],[175])
        self.assertEqual(sum(bool(r['Syllable in recording title']) for r in DAYS.values()),358)
        self.assertEqual(DAYS[81]['Syllable in recording title'],'SHa')
        self.assertEqual(DAYS[179]['Syllable in recording title'],'DHu')
        self.assertEqual(DAYS[361]['Title'],'Fire')
        self.assertEqual(DAYS[365]['Title'],'Air')

    def test_direct_day_lookup_and_filter(self):
        with patch('guide.engine',side_effect=AssertionError()):
            self.assertIn('no video',answer('What happened on day 337?',ESOTERIC,[])['answer'])
            self.assertEqual(len(answer('Open day 175',ESOTERIC,[])['sources']),3)
        self.assertIn('lesson=2.7',page(day='179'))
        self.assertIn('Edfu',page('edfu',selected=True))
        self.assertNotIn('id="day-337"',page('edfu',selected=True))

    def test_retrieval_for_three_named_interpreters(self):
        q='Compare Matías, BassForge and Hancock at Edfu on day 179'
        self.assertEqual(matching_cases(q)[0]['ID'],'daily-edfu')
        urls={r['url'] for r in context(q,ESOTERIC,[])}
        self.assertTrue({SOURCES[k]['Read'] for k in ('dy179','dyedfub','dyedfuh','dyedplate')}<=urls)
        with patch('guide.engine',side_effect=AssertionError()):
            a=answer(CASES['daily-aby']['Question'],ESOTERIC,[])
        self.assertIn('crystal',a['answer'])
