import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from archive import context
from comparisons import ESOTERIC, CASES, SOURCES, matching_cases, room
from guide import answer, ROOT, ROADMAP

class VoiceSelector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_mode=False
        self.reading=False
        self.selected=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='select':self.in_mode=attrs.get('id')=='mode'
        if self.in_mode and tag=='option':self.reading='selected' in attrs
    def handle_endtag(self,tag):
        if tag=='select':self.in_mode=False
        if tag=='option':self.reading=False
    def handle_data(self,data):
        if self.reading:self.selected.append(data)

class EsotericFirstTest(unittest.TestCase):
    def test_default_voice_and_phase_entrances(self):
        p=VoiceSelector();p.feed((ROOT/'app/index.html').read_text())
        self.assertEqual(p.selected,[ESOTERIC])
        for phase in ROADMAP:self.assertTrue(phase['steps'][0]['opening'])
        self.assertIn('Ashby',ROADMAP[0]['steps'][-1]['opening'])

    def test_case_returns_interpreter_before_ancient_scene(self):
        for case in CASES.values():
            with self.subTest(case=case['ID']),patch('guide.engine',side_effect=AssertionError()):
                result=answer(case['Question'],ESOTERIC,[])
                self.assertTrue(result['answer'].startswith(case['Esoteric reading']))
                self.assertGreater(result['answer'].index(case['Ancient observation']),0)
                urls={r['url'] for r in result['sources']}
                for key in case['Esoteric sources'].split():self.assertIn(SOURCES[key]['Read'],urls)

    def test_two_named_interpreters_and_wall(self):
        refs=context('Compare BassForge and Graham Hancock on the fourth hour at KV34',ESOTERIC,[])
        urls={r['url'] for r in refs};self.assertTrue({SOURCES[k]['Read'] for k in ('bassforge','hancock','fourth')}<=urls)
        self.assertEqual(context('How does Gadalla read the harpists?',ESOTERIC,[])[0]['url'],SOURCES['gad']['Read'])

    def test_comparison_room_and_selection(self):
        page=room()
        self.assertLess(page.index('Read from within the tradition'),page.index('Ancient observation'))
        with patch('guide.engine',side_effect=RuntimeError()):
            result=answer('How would Ashby interpret the gesture?',ESOTERIC,[],lesson_id='1.5')
        self.assertIn('Lesson 1.5',result['sources'][0]['title'])
        self.assertIn(SOURCES['hand']['Read'],{r['url'] for r in result['sources']})

    def test_authorship_of_the_fourth_hour_exercise(self):
        with patch('guide.engine',side_effect=AssertionError()):
            result=answer('What could the fourth hour at KV34 teach a traveler in Hancock’s reading?',ESOTERIC,[])
        self.assertIn('guide’s exercise',result['answer'])
        self.assertEqual([r['url'] for r in result['sources']],[SOURCES[k]['Read'] for k in ('hancock','fourth')])

    def test_de_stefano_wall_and_chamber_groups(self):
        self.assertEqual(matching_cases('What does Matias de Estefano say about Kom Ombo?')[0]['ID'],'md-ears')
        self.assertEqual(matching_cases('What did Matias say about temple resonance?')[0]['ID'],'md-calibrate')
        expected=[SOURCES[k]['Read'] for k in ('mdg02','mdg05','mdg15')]
        refs=context('Compare King’s Chamber groups 2, 5 and 15',ESOTERIC,[])
        self.assertEqual([r['url'] for r in refs[:3]],expected)
        with patch('guide.engine',side_effect=RuntimeError()):
            result=answer('Compare group 2 with groups 5 and 15',ESOTERIC,[],lesson_id='10.8')
        self.assertIn('Lesson 10.8',result['sources'][0]['title'])
        self.assertEqual([r['url'] for r in result['sources'][1:4]],expected)
        self.assertIn(SOURCES['mdg05']['Observation']+' [3]',result['answer'])
        self.assertIn(SOURCES['mdg15']['Observation']+' [4]',result['answer'])
