
from decimal import Decimal

from src.gold_valuation import (
    calculate_net_weight,
    calculate_fine_weight,
    calculate_average_price
)

import pandas as pd


def test_net_weight():

    result = calculate_net_weight(20, 2)

    assert result == Decimal("17.640")


def test_22k_fine_weight():

    result = calculate_fine_weight(
        Decimal("17.640"), 22
    )

    assert result == Decimal("17.640")


def test_20k_fine_weight():

    result = calculate_fine_weight(
        Decimal("17.640"), 20
    )

    assert result == Decimal("16.035")

def test_18k_fine_weight():

    result = calculate_fine_weight(
        Decimal("17.640"), 18
    )

    assert result == Decimal("14.430")


def test_below_18k():

    result = calculate_fine_weight(
        Decimal("17.640"), 14
    )

    assert result == Decimal("0.000")


def test_average_price():

    prices = pd.DataFrame({
        "price_date": [
            "2026-08-01",
            "2026-08-02",
            "2026-08-03"
        ],
        "price_22k_per_gram": [
            9000, 9100, 9200
        ]
    })

    result = calculate_average_price(
        prices, "2026-08-03"
    )

    assert result == Decimal("9100.00")
