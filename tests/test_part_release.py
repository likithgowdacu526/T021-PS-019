
import pandas as pd
from decimal import Decimal

from src.part_release import process_part_release


def sample_items():
    return pd.DataFrame([
        {
            "item_id": "ITEM-A",
            "packet_id": "PKT-001",
            "gross_weight_g": 10.204,
            "stone_weight_g": 0,
            "purity_karat": 22,
            "pledged_on": "2026-04-15"
        },
        {
            "item_id": "ITEM-B",
            "packet_id": "PKT-001",
            "gross_weight_g": 5.102,
            "stone_weight_g": 0,
            "purity_karat": 22,
            "pledged_on": "2026-04-15"
        },
        {
            "item_id": "ITEM-C",
            "packet_id": "PKT-001",
            "gross_weight_g": 86.735,
            "stone_weight_g": 0,
            "purity_karat": 22,
            "pledged_on": "2026-04-15"
        }
    ])


def test_part_release_fee():
    result = process_part_release(
        "PKT-001", sample_items(),
        ["ITEM-B"],
        500000, 0, 10000,
        "2026-09-21"
    )

    assert result["total_release_fees"] == Decimal("100.00")


def test_release_in_requested_order():
    result = process_part_release(
        "PKT-001", sample_items(),
        ["ITEM-A", "ITEM-B"],
        700000, 0, 10000,
        "2026-09-21"
    )

    assert result["released_items"][0]["item_id"] == "ITEM-B"
    assert result["rejected_items"][0]["item_id"] == "ITEM-A"


def test_release_keeps_ltv_within_75_percent():
    result = process_part_release(
        "PKT-001", sample_items(),
        ["ITEM-B"],
        700000, 0, 10000,
        "2026-09-21"
    )

    assert result["final_ltv_pct"] <= Decimal("75.00")


def test_release_fee_only_for_successful_items():
    result = process_part_release(
        "PKT-001", sample_items(),
        ["ITEM-A", "ITEM-B"],
        700000, 0, 10000,
        "2026-09-21"
    )

    assert result["total_release_fees"] == Decimal("100.00")
    assert len(result["released_items"]) == 1
    assert len(result["rejected_items"]) == 1

