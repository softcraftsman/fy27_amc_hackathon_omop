"""Formatting changes must preserve report behavior."""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reference_consumers as reports


class ContrastTests(unittest.TestCase):
    def test_visual_style_preserves_queries_positions_and_denominator_settings(self):
        item = reports.table_visual("counts", "Counts", [
            ("fact", "Count", True)], 24, 24, 500, 300, 1)
        before = copy.deepcopy(item)
        reports.style_visual(item)
        self.assertEqual(item["position"], before["position"])
        self.assertEqual(item["visual"]["query"], before["visual"]["query"])
        self.assertEqual(item["visual"]["objects"]["total"], before["visual"]["objects"]["total"])
        values = item["visual"]["objects"]["values"][0]["properties"]
        self.assertNotEqual(values["backColorPrimary"], values["backColorSecondary"])
        self.assertEqual(values["wordWrap"], reports.literal(True))

    def test_page_style_preserves_filters_and_size(self):
        page = {"name": "page", "width": 1280, "filterConfig": {"filters": []}}
        before = copy.deepcopy(page)
        reports.style_page(page)
        for key in before:
            self.assertEqual(page[key], before[key])


if __name__ == "__main__":
    unittest.main()
