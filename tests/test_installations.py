import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PhysicalInstallationsTest(unittest.TestCase):
    def setUp(self):
        self.rooms = json.loads((ROOT / 'app/rooms.json').read_text())
        phases = json.loads((ROOT / 'app/roadmap.json').read_text())
        self.lessons = {s['id']: s for phase in phases for s in phase['steps']}

    def test_every_room_has_an_accessible_kit_and_a_walkable_route(self):
        for room in self.rooms.values():
            with self.subTest(room=room['name']):
                self.assertIn(room['lesson'], self.lessons)
                paths = {s['key']: s for s in room['stations']}
                for step in room['passage']:
                    plate = paths[step['plate']]
                    self.assertTrue((ROOT / 'library/images' / plate['image']).is_file())
                pdf = ROOT / 'library/room-kits' / room['pack']
                with pdf.open('rb') as stream:
                    self.assertEqual(stream.read(5), b'%PDF-')

    def test_cut_cards_have_distinct_photos_and_one_parent_witness(self):
        cards = self.rooms['address']['stations']
        self.assertEqual([card['key'] for card in cards], ['R', 'E', 'H'])
        self.assertEqual(len({card['image'] for card in cards}), 3)
        self.assertEqual(len({card['source'] for card in cards}), 1)
        self.assertTrue(self.rooms['address']['routing'])

    def test_chamber_lessons_include_minutes_and_credit_for_their_first_image(self):
        for key in ('mendes', 'address'):
            lesson = self.lessons[self.rooms[key]['lesson']]
            self.assertGreater(lesson['minutes'], 0)
            self.assertTrue(lesson['imageCredit'])
