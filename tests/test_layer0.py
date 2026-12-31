import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from vision.layer0 import layer0
from vision.memory import Memory


class Layer0Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.memory = Memory(Path(self.dir.name) / "memory.json")
        self.now = datetime(2027, 1, 1, 18, 30, tzinfo=ZoneInfo("Asia/Kolkata"))

    def tearDown(self) -> None:
        self.dir.cleanup()

    def test_time_and_date(self) -> None:
        self.assertIn("06:30 PM", layer0("what is the time?", self.memory, self.now) or "")
        self.assertIn("01 January 2027", layer0("date", self.memory, self.now) or "")

    def test_remember_and_recall(self) -> None:
        self.assertIn("Remembered", layer0("remember: exam on Monday", self.memory) or "")
        self.assertIn("exam", layer0("recall exam", self.memory) or "")

    def test_fallthrough(self) -> None:
        self.assertIsNone(layer0("write a sorting algorithm", self.memory))
        self.assertIsNone(layer0("remember:", self.memory))


if __name__ == "__main__":
    unittest.main()
