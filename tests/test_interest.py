
from decimal import Decimal
import pytest

from src.interest import (
    calculate_simple_interest,
    calculate_late_penalty,
    get_monthly_due_dates,
    calculate_loan_interest
)


def test_30_day_interest():

    result = calculate_simple_interest(
        100000, 12,
        "2026-01-01",
        "2026-01-31"
    )

    assert result == Decimal("986.30")


def test_one_year_interest():

    result = calculate_simple_interest(
        100000, 12,
        "2025-01-01",
        "2026-01-01"
    )

    assert result == Decimal("12000.00")


def test_late_penalty():

    result = calculate_late_penalty(
        986.30,
        "2026-01-31",
        "2026-03-02"
    )

    assert result == Decimal("1.62")


def test_no_late_penalty():

    result = calculate_late_penalty(
        986.30,
        "2026-01-31",
        "2026-01-31"
    )

    assert result == Decimal("0.00")


def test_monthly_due_dates():

    result = get_monthly_due_dates(
        "2026-01-15",
        "2026-04-15"
    )

    assert [str(d) for d in result] == [
        "2026-02-15",
        "2026-03-15",
        "2026-04-15"
    ]


def test_bullet_interest_before_maturity():

    result = calculate_loan_interest(
        100000,
        12,
        "2026-01-01",
        "2026-02-01",
        "2026-01-01",
        "BULLET_6M",
        "2026-07-01"
    )

    assert result["interest_to_maturity"] == Decimal("1019.18")
    assert result["post_maturity_interest"] == Decimal("0.00")


def test_bullet_interest_after_maturity():

    result = calculate_loan_interest(
        100000,
        12,
        "2026-01-01",
        "2026-08-01",
        "2026-01-01",
        "BULLET_6M",
        "2026-07-01"
    )

    assert result["interest_to_maturity"] == Decimal("5950.68")
    assert result["post_maturity_interest"] == Decimal("1019.18")


def test_invalid_date_range():

    with pytest.raises(ValueError):

        calculate_simple_interest(
            100000,
            12,
            "2026-02-01",
            "2026-01-01"
        )
