import unittest

from calculator import (
    calc_bonus,
    calc_compensation,
    calc_leave_compensation,
    calc_package,
    daily_wage_from_annual_basic_salary,
    daily_wage_from_monthly,
)


class TestCalcCompensation(unittest.TestCase):
    BEIJING_AVG = 15701.08

    def test_standard_earner(self):
        result = calc_compensation(self.BEIJING_AVG, 10_000, 10)
        self.assertFalse(result.is_capped)
        self.assertEqual(result.monthly_base, 10_000)
        self.assertEqual(result.effective_years, 10)
        self.assertEqual(result.total, 100_000)

    def test_high_earner_capped_at_12_years(self):
        result = calc_compensation(self.BEIJING_AVG, 50_000, 14)
        self.assertTrue(result.is_capped)
        self.assertEqual(result.monthly_base, 47_103.24)
        self.assertEqual(result.effective_years, 12)
        self.assertEqual(result.total, 565_238.88)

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
        package = calc_package(15_701.08, 10_000, 10, bonus_months=3)
        self.assertEqual(package.statutory.total, 100_000)
        self.assertIsNotNone(package.bonus)
        assert package.bonus is not None
        self.assertEqual(package.bonus.total, 30_000)
        self.assertEqual(package.grand_total, 130_000)


class TestCalcLeave(unittest.TestCase):
    def test_statutory_annual_default_triple(self):
        daily = daily_wage_from_monthly(21_750)
        leave = calc_leave_compensation(daily, statutory_annual_days=5)
        self.assertAlmostEqual(leave.total, 5 * daily * 3)

    def test_statutory_annual_negotiated_double(self):
        daily = daily_wage_from_monthly(21_750)
        leave = calc_leave_compensation(
            daily, statutory_annual_days=5, statutory_annual_multiplier=2
        )
        self.assertAlmostEqual(leave.total, 5 * daily * 2)

    def test_welfare_annual_from_basic_salary(self):
        basic = 360_000
        welfare_daily = daily_wage_from_annual_basic_salary(basic)
        leave = calc_leave_compensation(
            0,
            welfare_annual_days=3,
            welfare_annual_basic_salary=basic,
            welfare_annual_multiplier=1,
        )
        self.assertAlmostEqual(welfare_daily, basic / 250)
        self.assertAlmostEqual(leave.total, 3 * welfare_daily)


if __name__ == "__main__":
    unittest.main()
