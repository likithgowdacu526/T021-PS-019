from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime, timedelta

MAX_LTV = Decimal("75.00")
MARGIN_CALL_DAYS = 3
CURE_PERIOD_DAYS = 7


def to_decimal(value):
    return Decimal(str(value))


def to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def calculate_ltv(
    principal,
    accrued_interest,
    fine_weight,
    current_gold_price
):
    principal = to_decimal(principal)
    accrued_interest = to_decimal(accrued_interest)
    fine_weight = to_decimal(fine_weight)
    current_gold_price = to_decimal(current_gold_price)

    if min(principal, accrued_interest, fine_weight, current_gold_price) < 0:
        raise ValueError("Values cannot be negative")

    gold_value = fine_weight * current_gold_price

    if gold_value <= 0:
        raise ValueError("Gold value must be greater than zero")

    ltv = (
        (principal + accrued_interest) / gold_value
    ) * Decimal("100")

    return ltv.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def is_business_day(check_date, holidays=()):
    check_date = to_date(check_date)
    holiday_dates = {to_date(day) for day in holidays}

    return (
        check_date.weekday() < 5
        and check_date not in holiday_dates
    )


def update_ltv_monitoring(
    state,
    observation_date,
    current_ltv,
    holidays=()
):
    observation_date = to_date(observation_date)
    current_ltv = to_decimal(current_ltv)

    if current_ltv < 0:
        raise ValueError("LTV cannot be negative")

    new_state = dict(state)

    new_state.setdefault("consecutive_breach_days", 0)
    new_state.setdefault("margin_call_active", False)
    new_state.setdefault("margin_call_date", None)
    new_state.setdefault("cure_deadline", None)
    new_state.setdefault("margin_call_cured", False)

    # Weekends and holidays do not count and do not
    # break an existing consecutive business-day streak.
    if not is_business_day(observation_date, holidays):
        new_state["business_day"] = False
        new_state["status"] = (
            "MARGIN_CALL"
            if new_state["margin_call_active"]
            else "NORMAL"
        )
        return new_state

    new_state["business_day"] = True

    if current_ltv > MAX_LTV:
        new_state["consecutive_breach_days"] += 1
    else:
        new_state["consecutive_breach_days"] = 0

    # Trigger a margin call after three consecutive
    # business days above 75%.
    if (
        new_state["consecutive_breach_days"] >= MARGIN_CALL_DAYS
        and not new_state["margin_call_active"]
    ):
        new_state["margin_call_active"] = True
        new_state["margin_call_cured"] = False
        new_state["margin_call_date"] = observation_date
        new_state["cure_deadline"] = (
            observation_date + timedelta(days=CURE_PERIOD_DAYS)
        )

    new_state["status"] = (
        "MARGIN_CALL"
        if new_state["margin_call_active"]
        else "NORMAL"
    )

    return new_state


def cure_margin_call(state, new_ltv, cure_date):
    new_ltv = to_decimal(new_ltv)
    cure_date = to_date(cure_date)

    if new_ltv < 0:
        raise ValueError("LTV cannot be negative")

    updated_state = dict(state)

    if not updated_state.get("margin_call_active", False):
        raise ValueError("No active margin call")

    deadline = to_date(updated_state["cure_deadline"])

    if cure_date > deadline:
        raise ValueError("Margin call cure period has expired")

    if new_ltv > MAX_LTV:
        raise ValueError("LTV must be 75% or below to cure")

    updated_state["margin_call_active"] = False
    updated_state["margin_call_cured"] = True
    updated_state["cure_date"] = cure_date
    updated_state["consecutive_breach_days"] = 0
    updated_state["status"] = "NORMAL"

    return updated_state
