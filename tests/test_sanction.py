
import pytest

from decimal import Decimal

from src.loan_sanction import (
    sanction_loan,
    get_interest_rate
)


def test_successful_sanction():

    result = sanction_loan(
        customer_id="CUS-001",
        packet_id="PKT-001",
        requested_amount=140000,
        valuation=200000,
        existing_customer_principal=0,
        scheme="BULLET_6M"
    )

    assert result["sanctioned_amount"] == Decimal("140000.00")
    assert result["ltv_pct"] == Decimal("70.00")
    assert result["rate_pct"] == Decimal("18")


def test_75_percent_ltv_allowed():

    result = sanction_loan(
        "CUS-001", "PKT-001",
        150000, 200000, 0, "BULLET_6M"
    )

    assert result["ltv_pct"] == Decimal("75.00")


def test_above_75_percent_rejected():

    with pytest.raises(ValueError):

        sanction_loan(
            "CUS-001", "PKT-001",
            150001, 200000, 0, "BULLET_6M"
        )


def test_minimum_loan_amount():

    with pytest.raises(ValueError):

        sanction_loan(
            "CUS-001", "PKT-001",
            9999, 200000, 0, "BULLET_6M"
        )


def test_customer_limit():

    with pytest.raises(ValueError):

        sanction_loan(
            "CUS-001", "PKT-001",
            200000, 300000, 4900000, "BULLET_6M"
        )


def test_interest_rate_bands():

    assert get_interest_rate(50, "BULLET_6M") == Decimal("12")

    assert get_interest_rate(60, "BULLET_6M") == Decimal("15")

    assert get_interest_rate(70, "BULLET_6M") == Decimal("18")


def test_bullet_12m_loading():

    assert get_interest_rate(60, "BULLET_12M") == Decimal("16")

    assert get_interest_rate(70, "BULLET_12M") == Decimal("19")


def test_monthly_12m_no_loading():

    assert get_interest_rate(60, "MONTHLY_12M") == Decimal("15")
