import unittest

from calculator import calc_bonus, calc_compensation, calc_package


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


class TestCalcBonus(unittest.TestCase):
    def test_bonus_plus_three(self):
        result = calc_bonus(120_000, 3)
        self.assertEqual(result.monthly_from_annual, 10_000)
        self.assertEqual(result.total, 30_000)

    def test_package_n_plus_three(self):
        package = calc_package(
            11_937, 10_000, 10, bonus_months=3, annual_income=120_000
        )
        self.assertEqual(package.statutory.total, 100_000)
        self.assertIsNotNone(package.bonus)
        assert package.bonus is not None
        self.assertEqual(package.bonus.total, 30_000)
        self.assertEqual(package.grand_total, 130_000)


if __name__ == "__main__":
    unittest.main()
