import unittest
from pathlib import Path

from pptx import Presentation


class PresentationTests(unittest.TestCase):
    def test_overview_has_eight_slides_without_rehearsal_notes(self):
        root = Path(__file__).resolve().parents[1]
        presentation = Presentation(root / "submission" / "final_presentation.pptx")
        self.assertEqual(len(presentation.slides), 8)
        for index, slide in enumerate(presentation.slides, 1):
            with self.subTest(slide=index):
                self.assertFalse(slide.has_notes_slide)


if __name__ == "__main__":
    unittest.main()
