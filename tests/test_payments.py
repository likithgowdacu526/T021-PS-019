
from decimal import Decimal
import pytest

from src.payments import apply_payment


def test_payment_allocation_order():
    result = apply_payment(
        1000, 100, 200, 300, 1000
    )

    assert result["penalty_paid"] == Decimal("100.00")
    assert result["interest_paid"] == Decimal("200.00")
    assert result["charges_paid"] == Decimal("300.00")
    assert result["principal_paid"] == Decimal("400.00")
    assert result["remaining_principal"] == Decimal("600.00")


def test_partial_payment_clears_penalty_first():
    result = apply_payment(
        50, 100, 200, 300, 1000
    )

    assert result["penalty_paid"] == Decimal("50.00")
    assert result["interest_paid"] == Decimal("0.00")
    assert result["remaining_penalty"] == Decimal("50.00")


def test_payment_only_for_interest():
    result = apply_payment(
        200, 0, 200, 100, 1000
    )

    assert result["interest_paid"] == Decimal("200.00")
    assert result["charges_paid"] == Decimal("0.00")
    assert result["principal_paid"] == Decimal("0.00")


def test_full_settlement():
    result = apply_payment(
        1600, 100, 200, 300, 1000
    )

    assert result["remaining_penalty"] == Decimal("0.00")
    assert result["remaining_interest"] == Decimal("0.00")
    assert result["remaining_charges"] == Decimal("0.00")
    assert result["remaining_principal"] == Decimal("0.00")


def test_excess_payment():
    result = apply_payment(
        2000, 100, 200, 300, 1000
    )

    assert result["excess_payment"] == Decimal("400.00")


def test_invalid_payment():
    with pytest.raises(ValueError):
        apply_payment(-100, 0, 0, 0, 1000)


def test_negative_balance_rejected():
    with pytest.raises(ValueError):
        apply_payment(100, -10, 0, 0, 1000)
