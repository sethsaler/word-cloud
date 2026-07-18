import io
import unittest
import zipfile

from analyzer import analyze, extract_text


class AnalyzerTests(unittest.TestCase):
    def test_repeated_phrase_count(self):
        text = "The red door opened slowly. The red door opened slowly. The red door opened slowly."
        results = analyze(text, ns=(3,), min_count=2)
        result = next(item for item in results if item.phrase.lower() == "the red door")
        self.assertEqual(result.count, 3)

    def test_sentence_boundaries_do_not_cross(self):
        results = analyze("A bright green tree. Grows beside water.", ns=(3,), min_count=1)
        phrases = {item.phrase.lower() for item in results}
        self.assertNotIn("tree grows beside", phrases)

    def test_docx_extraction(self):
        xml = b'''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Hello </w:t></w:r><w:r><w:t>world</w:t></w:r></w:p><w:p><w:r><w:t>Next paragraph</w:t></w:r></w:p></w:body></w:document>'''
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("word/document.xml", xml)
        self.assertEqual(extract_text(output.getvalue(), "test.docx"), "Hello world\nNext paragraph")

    def test_stopword_filtering(self):
        results = analyze("one of the one of the", ns=(3,), min_count=2, ignore_all_stopword_phrases=True)
        self.assertEqual(results, [])

    def test_min_count_filtering(self):
        results = analyze("one two three. one two four.", ns=(3,), min_count=2)
        self.assertEqual(results, [])

    def test_collapse_subphrases_runs_without_error(self):
        text = (
            "The quiet river flowed north. The quiet river flowed north. "
            "The quiet river flowed north."
        )
        results = analyze(text, ns=(3, 4, 5), min_count=2, collapse_subphrases=True)
        phrases = {item.phrase.lower() for item in results}
        self.assertIn("the quiet river flowed north", phrases)
        self.assertNotIn("the quiet river", phrases)

    def test_hide_options_combined(self):
        text = "In the end it was fine. In the end it was fine."
        results = analyze(
            text,
            ns=(3, 4),
            min_count=2,
            ignore_all_stopword_phrases=True,
            collapse_subphrases=True,
        )
        self.assertTrue(all(item.count >= 2 for item in results))


if __name__ == "__main__":
    unittest.main()
