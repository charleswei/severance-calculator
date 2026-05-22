"""经济补偿金（N）计算逻辑。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompensationResult:
    monthly_base: float
    effective_years: float
    total: float
    is_capped: bool
    cap_monthly: float


def calc_compensation(
    avg_monthly_wage: float, income: float, years: float
) -> CompensationResult:
    """按《劳动合同法》第47条计算经济补偿金。

    月收入超过当地社平工资3倍的，按月工资3倍为基数，且年限最高按12年计算。
    """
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


def format_currency(value: float) -> str:
    return f"{value:,.2f}"
