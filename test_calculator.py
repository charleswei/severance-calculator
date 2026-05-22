import unittest

from calculator import calc_compensation


class TestCalcCompensation(unittest.TestCase):
    BEIJING_AVG = 11937.0

    def test_standard_earner(self):
        result = calc_compensation(self.BEIJING_AVG, 10_000, 10)
        self.assertFalse(result.is_capped)
        self.assertEqual(result.monthly_base, 10_000)
        self.assertEqual(result.effective_years, 10)
        self.assertEqual(result.total, 100_000)

    def test_high_earner_capped_at_12_years(self):
        result = calc_compensation(self.BEIJING_AVG, 50_000, 14)
        self.assertTrue(result.is_capped)
        self.assertEqual(result.monthly_base, 35_811)
        self.assertEqual(result.effective_years, 12)
        self.assertEqual(result.total, 429_732)

    def test_boundary_income_equals_cap(self):
        cap = 12_434 * 3
        result = calc_compensation(12_434, cap, 12)
        self.assertFalse(result.is_capped)
        self.assertEqual(result.total, cap * 12)


if __name__ == "__main__":
    unittest.main()
