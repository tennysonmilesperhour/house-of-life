import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from archive import comparison_records, context, ROOT
from comparisons import CASES, SOURCES, VOICE, matching_cases, room
from guide import answer, LESSONS

class ComparisonsTest(unittest.TestCase):
    def test_cases_link_to_sources_and_lessons(self):
        for case in CASES.values():
            self.assertIn(case['Lesson'], LESSONS)
            ids=case['Source IDs'].split()
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual([r['url'] for r in comparison_records(case)], [SOURCES[i]['Read'] for i in ids])
            for field in ('Rival reading','Discriminating observation','Conclusion'):
                self.assertTrue(case[field])
        for s in SOURCES.values():
            self.assertTrue(s['Read'].startswith('https://'))
            if s['Local file']:
                self.assertTrue((ROOT/s['Local file']).is_file())

    def test_selecting_a_case_is_reproducible_without_the_engine(self):
        c=CASES['blue']
        with patch('guide.engine',side_effect=AssertionError()):
            a=answer(c['Question'],VOICE,[])
        self.assertIn('Hatti',a['answer'])
        self.assertIn(c['Rival reading'],a['answer'])
        self.assertIn(SOURCES['optics']['Read'],[s['url'] for s in a['sources']])
        self.assertIn('compare=blue',room())

    def test_mixed_case_retrieval_keeps_both_witnesses(self):
        rs=context('Compare Richter at the Per-wer and the Karnak water clock',VOICE,[])
        urls={r['url'] for r in rs}
        self.assertIn(SOURCES['richter']['Read'],urls)
        self.assertIn(SOURCES['clock']['Read'],urls)

    def test_general_followup_keeps_object_and_comparison_sources(self):
        q='Which observation would change the interpretation?'
        rs=context(q,VOICE,[{'q':'How does infrared imaging help read TT239?','a':'Reading the caption.'}])
        self.assertTrue(any(r['url']==SOURCES['bluewall']['Read'] for r in rs))
        with patch('guide.engine',side_effect=RuntimeError()):
            res=answer('Compare this with the Metternich Stela',VOICE,[],lesson_id='2.1')
        self.assertEqual(res['sources'][0]['local'],'library/images/C01657.jpg')
        self.assertIn(SOURCES['stelatext']['Read'],{r['url'] for r in res['sources']})

    def test_unfamiliar_pair_does_not_trigger_a_reviewed_case(self):
        self.assertFalse(matching_cases('Could a microscope have detected a spiral on this pendant?'))
