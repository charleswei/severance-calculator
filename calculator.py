"""经济补偿金（N）、公司 +N 与假期补偿计算逻辑。"""

from __future__ import annotations

from dataclasses import dataclass, field

# 《关于职工全年月平均工作时间和工资折算问题的通知》
MONTHLY_PAID_DAYS = 21.75
ANNUAL_PAID_DAYS = 250.0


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
class LeaveLineItem:
    category: str
    days: float
    daily_wage: float
    multiplier: float
    total: float
    legal_note: str


@dataclass(frozen=True)
class LeaveCompResult:
    daily_wage: float
    items: tuple[LeaveLineItem, ...] = field(default_factory=tuple)
    total: float = 0.0


@dataclass(frozen=True)
class PackageResult:
    statutory: CompensationResult
    bonus: BonusResult | None
    leave: LeaveCompResult | None
    grand_total: float


def daily_wage_from_monthly(monthly_income: float) -> float:
    return monthly_income / MONTHLY_PAID_DAYS


def daily_wage_from_annual(annual_income: float) -> float:
    return annual_income / ANNUAL_PAID_DAYS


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
    """公司额外 +N：全年工资总额 ÷ 12 × N。"""
    monthly_from_annual = annual_income / 12
    total = monthly_from_annual * bonus_months
    return BonusResult(
        annual_income=annual_income,
        bonus_months=bonus_months,
        monthly_from_annual=monthly_from_annual,
        total=total,
    )


def calc_statutory_annual_leave_unused(
    days: float, daily_wage: float
) -> LeaveLineItem:
    """未休法定带薪年休假。

    《企业职工带薪年休假实施办法》第10条：应按日工资收入的300%支付未休年休假工资报酬。
    """
    multiplier = 3.0
    return LeaveLineItem(
        category="statutory_annual",
        days=days,
        daily_wage=daily_wage,
        multiplier=multiplier,
        total=days * daily_wage * multiplier,
        legal_note="《年休假办法》第10条：未休法定年休假按日工资300%支付",
    )


def calc_statutory_holiday_work(
    days: float, daily_wage: float, multiplier: float
) -> LeaveLineItem:
    """法定节假日加班（未安排补休）。

    《劳动法》第44条：法定休假日安排工作的，支付不低于工资300%的报酬（法定最低3倍）。
    """
    return LeaveLineItem(
        category="statutory_holiday",
        days=days,
        daily_wage=daily_wage,
        multiplier=multiplier,
        total=days * daily_wage * multiplier,
        legal_note="《劳动法》第44条：法定节假日加班法定最低300%",
    )


def calc_welfare_annual_leave(
    days: float, daily_wage: float, multiplier: float
) -> LeaveLineItem:
    """未休福利年假（公司制度，非国家强制标准）。"""
    return LeaveLineItem(
        category="welfare_annual",
        days=days,
        daily_wage=daily_wage,
        multiplier=multiplier,
        total=days * daily_wage * multiplier,
        legal_note="福利年假按劳动合同/员工手册约定折算（本工具按所选倍数估算）",
    )


def calc_leave_compensation(
    daily_wage: float,
    *,
    statutory_annual_days: float | None = None,
    statutory_holiday_days: float | None = None,
    statutory_holiday_multiplier: float | None = None,
    welfare_annual_days: float | None = None,
    welfare_annual_multiplier: float | None = None,
) -> LeaveCompResult:
    items: list[LeaveLineItem] = []
    if statutory_annual_days is not None and statutory_annual_days > 0:
        items.append(calc_statutory_annual_leave_unused(statutory_annual_days, daily_wage))
    if (
        statutory_holiday_days is not None
        and statutory_holiday_days > 0
        and statutory_holiday_multiplier is not None
    ):
        items.append(
            calc_statutory_holiday_work(
                statutory_holiday_days, daily_wage, statutory_holiday_multiplier
            )
        )
    if (
        welfare_annual_days is not None
        and welfare_annual_days > 0
        and welfare_annual_multiplier is not None
    ):
        items.append(
            calc_welfare_annual_leave(
                welfare_annual_days, daily_wage, welfare_annual_multiplier
            )
        )
    total = sum(i.total for i in items)
    return LeaveCompResult(daily_wage=daily_wage, items=tuple(items), total=total)


def calc_package(
    avg_monthly_wage: float,
    income: float,
    years: float,
    *,
    bonus_months: float | None = None,
    annual_income: float | None = None,
    leave: LeaveCompResult | None = None,
) -> PackageResult:
    statutory = calc_compensation(avg_monthly_wage, income, years)
    bonus: BonusResult | None = None
    if bonus_months is not None and annual_income is not None:
        bonus = calc_bonus(annual_income, bonus_months)
    leave_total = leave.total if leave else 0.0
    bonus_total = bonus.total if bonus else 0.0
    grand_total = statutory.total + bonus_total + leave_total
    return PackageResult(
        statutory=statutory,
        bonus=bonus,
        leave=leave,
        grand_total=grand_total,
    )


def format_currency(value: float) -> str:
    return f"{value:,.2f}"
