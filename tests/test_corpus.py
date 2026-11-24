import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import corpus


@unittest.skipUnless(corpus.BOOK.is_file(), 'The original edition is required.')
class CorpusReaderTest(unittest.TestCase):
    def test_each_annotated_sentence_opens_with_its_credited_edition(self):
        with (corpus.ROOT / 'catalogues/egyptian-passages.csv').open() as table:
            for row in csv.DictReader(table):
                with self.subTest(reading=row['Reading']):
                    selected = corpus.passage_record(row['Text ID'], row['Sentence ID'])
                    self.assertEqual(selected['url'], row['Edition line'])
                    self.assertIn(row['Editor’s sentence translation'], selected['body'])
                    self.assertIn(row['Guide’s English reading'], selected['body'])
                    self.assertIn('id="' + row['Sentence ID'] + '"', corpus.page('', row['Text ID']))

    def test_damaged_source_keeps_translation_and_original_link(self):
        witness = '25P6GAEBZVDFVFKUJD3KD27U7Q'
        result = corpus.page('', witness)
        self.assertIn('malformed markup', result)
        self.assertIn(corpus.BASE + witness + '.xml', result)
        self.assertIn('Ask the guide about this passage', result)

    def test_unknown_selection_is_not_assigned_a_nearby_sentence(self):
        self.assertIsNone(corpus.passage_record(corpus.COW, 'tlaUnknown'))
