import unittest

from htn_starter import results_page


class ReportTests(unittest.TestCase):
    def test_results_page_is_up_to_date(self):
        # If this fails, regenerate with: python3 -m htn_starter.results_page
        on_disk = results_page.TARGET.read_text(encoding="utf-8")
        self.assertEqual(on_disk, results_page.build_results_page())

    def test_results_page_covers_every_section(self):
        text = results_page.build_results_page()
        for heading in ("Public scenarios", "Extra scenarios", "Second mission",
                        "HTN versus greedy"):
            self.assertIn(heading, text)
        self.assertIn("7/7 scenarios behaved as expected", text)
        self.assertIn("12/12 scenarios behaved as expected", text)
        self.assertIn("4/4 scenarios behaved as expected", text)
