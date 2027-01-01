import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication

from app import MainWindow


class FrontendSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()
        self.window.set_language("zh")
        self.window.items = [
            {"index": i, "name": f"photo{i + 1}.jpg", "path": f"photo{i + 1}.jpg",
             "sizeText": "1 KB", "enabled": True, "rotation": 0, "mirror": 0}
            for i in range(5)
        ]
        self.window.original_items = [dict(item) for item in self.window.items]
        self.window.populate_table()

    def tearDown(self):
        self.window.close()

    def test_reverse_reverses_all_rows(self):
        self.window.reverse()
        self.assertEqual([item["index"] for item in self.window.items], [4, 3, 2, 1, 0])

    def test_build_args_use_original_indexes_and_margin(self):
        with tempfile.TemporaryDirectory() as directory:
            self.window.source_path = directory
            self.window.output.setText(str(Path(directory) / "out.pdf"))
            self.window.table.selectRow(1)
            self.window.transform_selected(90, 1)
            self.window._advanced["margin"] = 12
            args = self.window.build_args()
        self.assertIn("--rotations", args)
        rotations = args[args.index("--rotations") + 1].split(",")
        self.assertEqual(rotations[1], "90")
        mirrors = args[args.index("--mirrors") + 1].split(",")
        self.assertEqual(mirrors[1], "1")
        self.assertEqual(args[args.index("--margin-mm") + 1], "12")
        self.assertNotIn("--compression-mode", args)
        self.assertNotIn("--preset", args)

    def test_page_mode_only_sends_paper_for_fixed_paper(self):
        with tempfile.TemporaryDirectory() as directory:
            self.window.source_path = directory
            self.window.output.setText(str(Path(directory) / "out.pdf"))
            args = self.window.build_args()
            self.assertNotIn("--paper", args)
            self.window.page_mode.setCurrentIndex(2)
            args = self.window.build_args()
            self.assertIn("--paper", args)

    def test_language_switch_updates_headers_and_controls(self):
        self.window.set_language("en")
        self.assertEqual(self.window.source_card.title(), "Source")
        self.assertEqual(self.window.table.horizontalHeaderItem(1).text(), "File")
        self.assertEqual(self.window.page_mode.itemText(0), "Original ratio")
        self.assertIn("Images to Encrypted PDF", self.window.windowTitle())

    def test_password_mismatch_is_rejected_without_args(self):
        with tempfile.TemporaryDirectory() as directory:
            self.window.source_path = directory
            self.window.output.setText(str(Path(directory) / "out.pdf"))
            self.window.pdf_pass.setText("one")
            self.window.pdf_pass_confirm.setText("two")
            self.assertIsNone(self.window.build_args())


if __name__ == "__main__":
    unittest.main()
