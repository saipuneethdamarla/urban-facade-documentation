import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from urbandoc import book, data  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "examples", "example_project", "project.json")


class DataTests(unittest.TestCase):
    def test_missing_values_are_not_observable(self):
        P = book.Project(EXAMPLE)
        b = P.sides[0].buildings[2]
        self.assertIsNone(b.height)
        self.assertIsNone(b.ac)
        self.assertEqual(P.sides[0].buildings[4].use, data.NO)

    def test_counts_leave_out_unknown(self):
        P = book.Project(EXAMPLE)
        s = P.sides[0]
        seen, known = s.mark("ac")
        self.assertEqual(known, len(s.buildings) - 1)   # one null in the example
        self.assertLessEqual(seen, known)

    def test_bad_value_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s.json"), "w") as f:
                json.dump({"buildings": [{"n": 1, "use": "Spaceport", "width_m": 5}]}, f)
            with open(os.path.join(d, "p.json"), "w") as f:
                json.dump({"title": "T", "sides": [{"id": "a", "name": "A", "data": "s.json"}]}, f)
            with self.assertRaises(data.DataError):
                book.Project(os.path.join(d, "p.json"))

    def test_width_required(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s.json"), "w") as f:
                json.dump({"buildings": [{"n": 1}]}, f)
            with open(os.path.join(d, "p.json"), "w") as f:
                json.dump({"title": "T", "sides": [{"id": "a", "name": "A", "data": "s.json"}]}, f)
            with self.assertRaises(data.DataError):
                book.Project(os.path.join(d, "p.json"))


class BookTests(unittest.TestCase):
    def test_two_sides_give_thirteen_pages(self):
        P, c, pages, warnings = book.build(EXAMPLE)
        self.assertEqual(pages, 13)
        self.assertEqual(len(c.spreads), 7)
        self.assertTrue(all(len(s) > 0 for s in c.spreads[1:]))

    def test_no_invented_values_in_text(self):
        P, c, pages, warnings = book.build(EXAMPLE)
        text = " ".join(str(p[5]) for s in c.spreads for p in s if p[0] == "t")
        self.assertIn("not observable", text.lower())


if __name__ == "__main__":
    unittest.main()
