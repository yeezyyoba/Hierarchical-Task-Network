import contextlib
import io
import sys
import unittest
from unittest import mock

from htn_starter import showcase


class ShowcaseTests(unittest.TestCase):
    def test_showcase_runs_every_step(self):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["showcase"]), contextlib.redirect_stdout(out):
            self.assertEqual(showcase.main(), 0)
        text = out.getvalue()
        for number in range(1, len(showcase.STEPS) + 1):
            self.assertIn(f"\n{number}. ", text)
        self.assertIn("[backtrack]", text)
        self.assertIn("limit_reached", text)
        self.assertIn("Done.", text)
