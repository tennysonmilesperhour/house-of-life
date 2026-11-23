import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from archive import context, focused_context, search

class ProvenanceTest(unittest.TestCase):
    def test_plate_uses_its_own_monument(self):
        plate=search('C01619',1,'plate')[0]
        records=focused_context(plate,'Where is this wall?', 'Keeper of the gates', [])
        self.assertIn('Valley of the Queens',records[0]['title'])
        self.assertIn('south-west corner',records[0]['body'])
        for r in records:
            self.assertNotIn('Medinet Habu',r['body'])
            self.assertNotIn('scene 33',r['body'])
        self.assertTrue(all('nefertari' in (r['title']+r['body']).lower() for r in records))

    def test_modern_comparison_keeps_both_sides(self):
        records=context('Compare BassForge with Dendera acoustic measurements','Archivist',[])
        titles=[r['title'] for r in records]
        self.assertIn('BassForge on burial-wall navigation and downloads',titles)
        self.assertIn('Sound measurements at Dendera',titles)

    def test_wisdom_teacher_can_retrieve_distinct_notes_from_one_edition(self):
        titles=[r['title'] for r in context('How does Ptahhotep handle disagreement?', 'Wisdom teacher',[])]
        self.assertIn('Ptahhotep on conflict, speech and a council',titles)
        self.assertIn('Ptahhotep on listening, learning and humility',titles)

if __name__=='__main__':unittest.main()
