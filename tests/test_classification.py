import unittest

from analyze import run_sql


class ClassificationTest(unittest.TestCase):
    def test_boundary_and_exclusive_categories(self):
        rows = [
            ("2025-12", "双降", 998, 997),
            ("2025-12", "反向", 1002, 998),
            ("2025-12", "边界", 1001, 999),
            ("2025-12", "双平", 1000, 1000),
        ]
        strict, loose = run_sql(rows)
        self.assertEqual((strict["both_down"], strict["opposite"], strict["has_flat"]), (1, 2, 1))
        self.assertEqual((loose["both_down"], loose["opposite"], loose["has_flat"]), (1, 1, 2))


if __name__ == "__main__":
    unittest.main()
