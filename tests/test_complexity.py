"""Known LeetCode solutions and their Big O. Run: python3 tests/test_complexity.py"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "public"))
from complexity import estimate

CASES = Path(__file__).with_name("complexity_cases.txt").read_text()


class ComplexityTest(unittest.TestCase):
    def test_known_solutions(self):
        for block in re.split(r"^### ", CASES, flags=re.M)[1:]:
            header, code = block.split("\n", 1)
            title, time, space = (part.strip() for part in header.split("|"))
            with self.subTest(title):
                row = estimate(code)[0]
                self.assertEqual((row["time"], row["space"]), (time, space), row)


if __name__ == "__main__":
    unittest.main()
