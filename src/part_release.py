
from decimal import Decimal, ROUND_HALF_UP

from src.gold_valuation import (
    calculate_net_weight,
    calculate_fine_weight
)


RELEASE_FEE_PER_ITEM = Decimal("100.00")
MAX_RELEASE_LTV = Decimal("75")


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def calculate_item_fine_weight(item):
    net_weight = calculate_net_weight(
        item["gross_weight_g"],
        item["stone_weight_g"]
    )

    return calculate_fine_weight(
        net_weight,
        int(item["purity_karat"])
    )


def process_part_release(
    packet_id,
    items,
    requested_item_ids,
    principal,
    accrued_interest,
    current_gold_price,
    release_date
):
    """
    Process requested items in their given order.

    'items' must contain the items currently pledged in this packet.
    Items rejected for release remain pledged.
    """

    principal = money(principal)
    accrued_interest = money(accrued_interest)
    price = money(current_gold_price)

    if principal < 0 or accrued_interest < 0:
        raise ValueError("Loan balances cannot be negative")

    if price <= 0:
        raise ValueError("Gold price must be positive")

    if not requested_item_ids:
        raise ValueError("At least one item must be requested")

    packet_items = items[
        (items["packet_id"] == packet_id) &
        (items["pledged_on"] <= release_date)
    ]

    if packet_items.empty:
        raise ValueError("No pledged items found for this packet")

    item_lookup = {
        str(row["item_id"]): row
        for _, row in packet_items.iterrows()
    }

    if len(set(requested_item_ids)) != len(requested_item_ids):
        raise ValueError("Duplicate item IDs in release request")

    for item_id in requested_item_ids:
        if item_id not in item_lookup:
            raise ValueError(
                f"Item {item_id} is not currently pledged in this packet"
            )

    remaining_weight = sum(
        (
            calculate_item_fine_weight(row)
            for _, row in packet_items.iterrows()
        ),
        Decimal("0.000")
    )

    exposure = money(principal + accrued_interest)

    released_items = []
    rejected_items = []
    total_fees = Decimal("0.00")

    for item_id in requested_item_ids:
        item = item_lookup[item_id]
        item_weight = calculate_item_fine_weight(item)

        proposed_weight = remaining_weight - item_weight

        if proposed_weight <= 0:
            rejected_items.append({
                "item_id": item_id,
                "reason": "Cannot release all remaining collateral"
            })
            continue

        proposed_value = money(proposed_weight * price)

        resulting_ltv = (
            exposure / proposed_value
        ) * Decimal("100")

        if resulting_ltv <= MAX_RELEASE_LTV:
            remaining_weight = proposed_weight
            total_fees += RELEASE_FEE_PER_ITEM

            released_items.append({
                "item_id": item_id,
                "fine_weight_g": item_weight,
                "resulting_ltv_pct": resulting_ltv.quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )
            })
        else:
            rejected_items.append({
                "item_id": item_id,
                "reason": "Release would exceed 75% LTV"
            })

    remaining_value = money(remaining_weight * price)

    final_ltv = (
        exposure / remaining_value
    ) * Decimal("100")

    return {
        "packet_id": packet_id,
        "released_items": released_items,
        "rejected_items": rejected_items,
        "remaining_fine_weight_g": remaining_weight,
        "remaining_gold_value": remaining_value,
        "final_ltv_pct": final_ltv.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        ),
        "release_fee_per_item": RELEASE_FEE_PER_ITEM,
        "total_release_fees": money(total_fees)
    }

