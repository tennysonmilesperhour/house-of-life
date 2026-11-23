import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from archive import context, records


class LocatorTests(unittest.TestCase):
    def test_repeated_utterance_keeps_its_two_wall_locations(self):
        rows = context('Where is PT 219?', 'Archivist', [])
        locators = [r for r in rows if r['kind'] == 'Wall and utterance locator']
        self.assertEqual(len(locators), 2)
        self.assertTrue(all('Utterance 219' in r['title'] for r in locators))
        self.assertEqual(len({r['url'] for r in locators}), 2)

    def test_cavern_number_is_matched_with_its_own_edition(self):
        record = context('Which diagram is TT33 scene 68?', 'Archivist', [])[0]
        self.assertIn('LXVIII', record['title'])
        self.assertEqual(record['extra'], 'https://doi.org/10.17171/2-8-61')
        self.assertTrue(record['url'].endswith('#page=218'))

    def test_all_amduat_hours_and_ucl_core_numbers_have_locators(self):
        self.assertEqual([int(r['Hour']) for r in records('amduat-hours.csv')], list(range(1, 13)))
        self.assertEqual([int(r['Number']) for r in records('book-of-dead-numbers.csv')], list(range(1, 191)))

    def test_ninth_hour_rubric_is_attributed_to_its_edition(self):
        from guide import answer
        reply = answer('What did the ninth hour of the Amduat say to know while on earth?', 'Archivist', [])
        self.assertEqual(len(reply['sources']), 1)
        self.assertIn('PDF pages 199–200', reply['answer'])
        self.assertIn('Budge', reply['answer'])
