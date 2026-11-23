import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from guide import ROOT, ROADMAP, answer

class GuidedLessonTest(unittest.TestCase):
    def test_each_lesson_has_sources_and_exercise(self):
        for i,phase in enumerate(ROADMAP,1):
            for j,lesson in enumerate(phase['steps'],1):
                self.assertEqual(lesson['id'],f'{i}.{j}')
                self.assertTrue(all(lesson[k] for k in ('title','context','practice','check','sources')))
                for label,url,path in lesson['sources']:
                    self.assertTrue(label and url.startswith('https://'))
                    if path:self.assertTrue((ROOT/path).is_file(),path)

    def test_question_keeps_the_selected_source_and_modern_exercise(self):
        reply=answer('What is the difference between the ancient scene and the exercise?', 'Archivist', [],lesson_id='2.1')
        self.assertIn('modern exercise',reply['answer'])
        self.assertEqual(reply['sources'][0]['local'],'library/images/C01657.jpg')
        self.assertNotIn('Medinet Habu',reply['answer'])
