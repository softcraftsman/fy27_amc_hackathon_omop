"""Focused tests of directly authored instructor notebook frame selection."""
import ast
from pathlib import Path
import unittest


SOURCE = (
    Path(__file__).resolve().parents[3] / "fabric_instructor"
    / "01 - Patient Journey.Notebook" / "notebook-content.py"
)


class PatientJourneyFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names = {"JourneyCheckError", "require", "select_frame_index"}
        nodes = [
            node for node in ast.parse(SOURCE.read_text(encoding="utf-8")).body
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names
        ]
        cls.helpers = {}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<notebook-helpers>", "exec"),
             cls.helpers)

    def test_middle_slice_default_avoids_first_frame_of_volume(self):
        select = self.helpers["select_frame_index"]
        self.assertEqual(select(256, None), 128)
        self.assertEqual(select(255, None), 127)
        self.assertEqual(select(1, None), 0)

    def test_explicit_slice_is_preserved(self):
        select = self.helpers["select_frame_index"]
        self.assertEqual(select(256, 0), 0)
        self.assertEqual(select(256, 255), 255)

    def test_invalid_slices_fail_instead_of_wrapping_or_clamping(self):
        select = self.helpers["select_frame_index"]
        for frames, index in [(0, None), (256, -1), (256, 256), (256, 1.5), (256, True)]:
            with self.subTest(frames=frames, index=index):
                with self.assertRaises(self.helpers["JourneyCheckError"]):
                    select(frames, index)


if __name__ == "__main__":
    unittest.main()
