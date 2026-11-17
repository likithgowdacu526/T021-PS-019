
from decimal import Decimal
import pytest

from src.ltv_monitor import (
    calculate_ltv,
    update_ltv_monitoring,
    cure_margin_call
)


def test_calculate_ltv():
    result = calculate_ltv(70000, 2000, 10, 10000)
    assert result == Decimal("72.00")


def test_exactly_75_percent():
    result = calculate_ltv(75000, 0, 10, 10000)
    assert result == Decimal("75.00")


def test_invalid_gold_value():
    with pytest.raises(ValueError):
        calculate_ltv(50000, 0, 0, 10000)


def test_margin_call_after_three_business_days():
    state = {}

    state = update_ltv_monitoring(
        state, "2026-08-03", 76
    )
    assert state["consecutive_breach_days"] == 1

    state = update_ltv_monitoring(
        state, "2026-08-04", 76
    )
    assert state["consecutive_breach_days"] == 2

    state = update_ltv_monitoring(
        state, "2026-08-05", 76
    )

    assert state["margin_call_active"] is True
    assert state["margin_call_date"].isoformat() == "2026-08-05"


def test_holiday_does_not_break_streak():
    state = {}

    state = update_ltv_monitoring(
        state, "2026-08-03", 76,
        ["2026-08-04"]
    )

    state = update_ltv_monitoring(
        state, "2026-08-04", 76,
        ["2026-08-04"]
    )

    assert state["consecutive_breach_days"] == 1

    state = update_ltv_monitoring(
        state, "2026-08-05", 76,
        ["2026-08-04"]
    )

    state = update_ltv_monitoring(
        state, "2026-08-06", 76,
        ["2026-08-04"]
    )

    assert state["margin_call_active"] is True


def test_ltv_below_threshold_resets_streak():
    state = {}

    state = update_ltv_monitoring(state, "2026-08-03", 76)
    state = update_ltv_monitoring(state, "2026-08-04", 74)

    assert state["consecutive_breach_days"] == 0
    assert state["margin_call_active"] is False


def test_weekend_does_not_break_streak():
    state = {}

    state = update_ltv_monitoring(state, "2026-08-07", 76)
    state = update_ltv_monitoring(state, "2026-08-08", 76)
    state = update_ltv_monitoring(state, "2026-08-09", 76)

    assert state["consecutive_breach_days"] == 1


def test_margin_call_cured_on_seventh_day():
    state = {
        "consecutive_breach_days": 3,
        "margin_call_active": True,
        "margin_call_date": "2026-08-03",
        "cure_deadline": "2026-08-10"
    }

    result = cure_margin_call(
        state, 75, "2026-08-10"
    )

    assert result["margin_call_active"] is False
    assert result["margin_call_cured"] is True


def test_margin_call_cannot_be_cured_after_deadline():
    state = {
        "consecutive_breach_days": 3,
        "margin_call_active": True,
        "margin_call_date": "2026-08-03",
        "cure_deadline": "2026-08-10"
    }

    with pytest.raises(ValueError):
        cure_margin_call(state, 70, "2026-08-11")