"""经济补偿金（N）与公司 +N 补偿计算逻辑。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompensationResult:
    monthly_base: float
    effective_years: float
    total: float
    is_capped: bool
    cap_monthly: float


@dataclass(frozen=True)
class BonusResult:
    annual_income: float
    bonus_months: float
    monthly_from_annual: float
    total: float


@dataclass(frozen=True)
class PackageResult:
    statutory: CompensationResult
    bonus: BonusResult | None
    grand_total: float


def calc_compensation(
    avg_monthly_wage: float, income: float, years: float
) -> CompensationResult:
    """按《劳动合同法》第47条计算经济补偿金（N）。"""
    cap_monthly = avg_monthly_wage * 3
    if income > cap_monthly:
        monthly_base = cap_monthly
        effective_years = min(years, 12.0)
        is_capped = True
    else:
        monthly_base = income
        effective_years = years
        is_capped = False
    total = monthly_base * effective_years
    return CompensationResult(
        monthly_base=monthly_base,
        effective_years=effective_years,
        total=total,
        is_capped=is_capped,
        cap_monthly=cap_monthly,
    )


def calc_bonus(annual_income: float, bonus_months: float) -> BonusResult:
    """计算公司额外 +N 补偿：全年工资总额 ÷ 12 × N。"""
    monthly_from_annual = annual_income / 12
    total = monthly_from_annual * bonus_months
    return BonusResult(
        annual_income=annual_income,
        bonus_months=bonus_months,
        monthly_from_annual=monthly_from_annual,
        total=total,
    )


def calc_package(
    avg_monthly_wage: float,
    income: float,
    years: float,
    *,
    bonus_months: float | None = None,
    annual_income: float | None = None,
) -> PackageResult:
    statutory = calc_compensation(avg_monthly_wage, income, years)
    bonus: BonusResult | None = None
    if bonus_months is not None and annual_income is not None:
        bonus = calc_bonus(annual_income, bonus_months)
    grand_total = statutory.total + (bonus.total if bonus else 0.0)
    return PackageResult(statutory=statutory, bonus=bonus, grand_total=grand_total)


def format_currency(value: float) -> str:
    return f"{value:,.2f}"
