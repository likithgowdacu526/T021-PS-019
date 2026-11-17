
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from datetime import datetime, timedelta


# Purity conversion factors
PURITY_FACTORS = {
    22: Decimal("1.000"),
    20: Decimal("0.909"),
    18: Decimal("0.818")
}


# Rounding functions
def round_money(value):
    return Decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def round_weight(value):
    return Decimal(value).quantize(
        Decimal("0.001"),
        rounding=ROUND_HALF_UP
    )


# Step 1: Calculate net weight
def calculate_net_weight(gross_weight, stone_weight):

    gross = Decimal(str(gross_weight))
    stone = Decimal(str(stone_weight))

    if gross <= 0 or stone < 0 or stone >= gross:
        raise ValueError("Invalid gold weight")

    net_weight = (gross - stone) * Decimal("0.98")

    return round_weight(net_weight)


# Step 2: Calculate fine weight
def calculate_fine_weight(net_weight, purity):

    if purity not in PURITY_FACTORS:
        return Decimal("0.000")

    factor = PURITY_FACTORS[purity]

    fine_weight = Decimal(str(net_weight)) * factor

    return round_weight(fine_weight)


# Step 3: Calculate 30-day average gold price
def calculate_average_price(gold_prices, valuation_date):

    valuation_date = datetime.strptime(
        str(valuation_date), "%Y-%m-%d"
    ).date()

    start_date = valuation_date - timedelta(days=29)

    available_prices = []

    for _, row in gold_prices.iterrows():

        price_date = datetime.strptime(
            str(row["price_date"])[:10],
            "%Y-%m-%d"
        ).date()

        if start_date <= price_date <= valuation_date:

            price = Decimal(str(row["price_22k_per_gram"]))

            available_prices.append(price)

    if not available_prices:
        raise ValueError("No gold price history available")

    average = sum(
        available_prices, Decimal("0")
    ) / Decimal(len(available_prices))

    return round_money(average)


# Step 4: Calculate complete packet valuation
def calculate_packet_valuation(
    packet_id,
    items,
    gold_prices,
    valuation_date
):

    packet_items = items[
        (items["packet_id"] == packet_id) &
        (items["pledged_on"] <= valuation_date)
    ]

    if packet_items.empty:
        raise ValueError("No gold items found for this packet")

    total_net_weight = Decimal("0")
    total_fine_weight = Decimal("0")

    accepted_items = []
    rejected_items = []

    for _, item in packet_items.iterrows():

        item_id = item["item_id"]
        purity = int(item["purity_karat"])

        if purity < 18:
            rejected_items.append(item_id)
            continue

        if purity not in PURITY_FACTORS:
            rejected_items.append(item_id)
            continue

        net = calculate_net_weight(
            item["gross_weight_g"],
            item["stone_weight_g"]
        )

        fine = calculate_fine_weight(net, purity)

        total_net_weight += net
        total_fine_weight += fine

        accepted_items.append(item_id)

    total_net_weight = round_weight(total_net_weight)
    total_fine_weight = round_weight(total_fine_weight)

    average_price = calculate_average_price(
        gold_prices,
        valuation_date
    )

    valuation = round_money(
        total_fine_weight * average_price
    )

    eligible_amount = (
        valuation * Decimal("0.75")
    ).quantize(
        Decimal("1"),
        rounding=ROUND_DOWN
    )

    return {
        "packet_id": packet_id,
        "accepted_items": accepted_items,
        "rejected_items": rejected_items,
        "net_weight_g": total_net_weight,
        "fine_weight_g": total_fine_weight,
        "avg_price": average_price,
        "valuation": valuation,
        "eligible_amount": eligible_amount
    }
