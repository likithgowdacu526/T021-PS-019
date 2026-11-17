
import pytest
from decimal import Decimal

from src.top_up import calculate_top_up


def test_maximum_top_up():
    result = calculate_top_up(
        "GL-0003", "CUS-004",
        450000, 0, 100, 9000,
        "BULLET_6M", "MAX"
    )

    assert result["topup_amount"] == Decimal("180000.00")
    assert result["resulting_ltv_pct"] == Decimal("70.00")


def test_top_up_at_exactly_60_percent():
    result = calculate_top_up(
        "GL-0003", "CUS-004",
        540000, 0, 100, 9000,
        "BULLET_6M", "MAX"
    )

    assert result["current_ltv_pct"] == Decimal("60.00")
    assert result["resulting_ltv_pct"] == Decimal("70.00")


def test_top_up_rejected_above_60_percent():
    with pytest.raises(ValueError):
        calculate_top_up(
            "GL-0003", "CUS-004",
            540001, 0, 100, 9000,
            "BULLET_6M", "MAX"
        )


def test_top_up_above_70_percent_rejected():
    with pytest.raises(ValueError):
        calculate_top_up(
            "GL-0003", "CUS-004",
            450000, 0, 100, 9000,
            "BULLET_6M", 180001
        )


def test_top_up_separate_loan_line():
    result = calculate_top_up(
        "GL-0003", "CUS-004",
        450000, 0, 100, 9000,
        "BULLET_12M", "MAX"
    )

    assert result["loan_type"] == "TOP_UP_SEPARATE_LINE"
    assert result["rate_pct"] == Decimal("19")
