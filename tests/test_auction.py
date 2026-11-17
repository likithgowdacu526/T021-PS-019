
import pytest
from decimal import Decimal

from src.auction import (
    calculate_reserve_price,
    settle_auction
)


def test_reserve_price():
    result = calculate_reserve_price(100000)
    assert result == Decimal("85000.00")


def test_auction_expenses():
    result = settle_auction(
        100000, 90000, 10000, 2000, 50000, "2026-09-01"
    )

    assert result["auction_expenses"] == Decimal("1400.00")


def test_payment_allocation_order():
    result = settle_auction(
        100000, 90000, 10000, 2000, 50000, "2026-09-01"
    )

    assert result["interest_recovered"] == Decimal("10000.00")
    assert result["charges_recovered"] == Decimal("2000.00")
    assert result["principal_recovered"] == Decimal("50000.00")


def test_surplus_calculation():
    result = settle_auction(
        100000, 100000, 5000, 1000, 20000, "2026-09-01"
    )

    assert result["surplus_refund"] == Decimal("72500.00")
    assert result["deficit"] == Decimal("0.00")
    assert result["status"] == "SURPLUS_REFUND_DUE"


def test_deficit_calculation():
    result = settle_auction(
        100000, 85000, 10000, 5000, 100000, "2026-09-01"
    )

    assert result["deficit"] == Decimal("31350.00")
    assert result["surplus_refund"] == Decimal("0.00")
    assert result["status"] == "DEFICIT_RECOVERY_DUE"


def test_refund_deadline():
    result = settle_auction(
        100000, 100000, 5000, 1000, 20000, "2026-09-01"
    )

    assert str(result["refund_deadline"]) == "2026-10-01"


def test_below_reserve_price_rejected():
    with pytest.raises(ValueError):
        settle_auction(
            100000, 80000, 5000, 1000, 20000, "2026-09-01"
        )


def test_negative_balance_rejected():
    with pytest.raises(ValueError):
        settle_auction(
            100000, 90000, -1000, 1000, 20000, "2026-09-01"
        )
