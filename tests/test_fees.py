
from decimal import Decimal
import pytest

from src.fees import calculate_fees


def test_normal_fees():
    result = calculate_fees(100000, 2)

    assert result["processing_fee"] == Decimal("500.00")
    assert result["valuation_fee"] == Decimal("100.00")
    assert result["gst"] == Decimal("108.00")
    assert result["total_charges"] == Decimal("708.00")


def test_minimum_processing_fee():
    result = calculate_fees(10000, 1)

    assert result["processing_fee"] == Decimal("100.00")


def test_multiple_packets():
    result = calculate_fees(200000, 3)

    assert result["processing_fee"] == Decimal("1000.00")
    assert result["valuation_fee"] == Decimal("150.00")
    assert result["gst"] == Decimal("207.00")
    assert result["total_charges"] == Decimal("1357.00")


def test_invalid_loan_amount():
    with pytest.raises(ValueError):
        calculate_fees(0, 1)


def test_invalid_packet_count():
    with pytest.raises(ValueError):
        calculate_fees(100000, 0)
