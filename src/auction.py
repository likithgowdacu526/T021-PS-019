
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime, timedelta


ZERO = Decimal("0.00")
AUCTION_FIXED_EXPENSE = Decimal("500.00")
AUCTION_EXPENSE_RATE = Decimal("0.01")
RESERVE_RATE = Decimal("0.85")


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def to_date(value):
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    return datetime.strptime(str(value), "%Y-%m-%d").date()


def calculate_reserve_price(current_gold_value):
    current_gold_value = money(current_gold_value)

    if current_gold_value <= ZERO:
        raise ValueError("Gold value must be greater than zero.")

    return money(current_gold_value * RESERVE_RATE)


def settle_auction(
    current_gold_value,
    sale_proceeds,
    outstanding_interest,
    outstanding_charges,
    outstanding_principal,
    auction_date
):
    current_gold_value = money(current_gold_value)
    sale_proceeds = money(sale_proceeds)
    outstanding_interest = money(outstanding_interest)
    outstanding_charges = money(outstanding_charges)
    outstanding_principal = money(outstanding_principal)
    auction_date = to_date(auction_date)

    values = {
        "Sale proceeds": sale_proceeds,
        "Outstanding interest": outstanding_interest,
        "Outstanding charges": outstanding_charges,
        "Outstanding principal": outstanding_principal
    }

    for name, value in values.items():
        if value < ZERO:
            raise ValueError(f"{name} cannot be negative.")

    reserve_price = calculate_reserve_price(current_gold_value)

    if sale_proceeds < reserve_price:
        raise ValueError("Auction proceeds cannot be below reserve price.")

    # Deduct auction expenses first.
    auction_expenses = money(
        AUCTION_FIXED_EXPENSE
        + (sale_proceeds * AUCTION_EXPENSE_RATE)
    )

    if auction_expenses > sale_proceeds:
        raise ValueError("Auction proceeds are insufficient for expenses.")

    remaining = money(sale_proceeds - auction_expenses)

    # Apply remaining proceeds in the required order.
    interest_recovered = min(remaining, outstanding_interest)
    remaining = money(remaining - interest_recovered)

    charges_recovered = min(remaining, outstanding_charges)
    remaining = money(remaining - charges_recovered)

    principal_recovered = min(remaining, outstanding_principal)
    remaining = money(remaining - principal_recovered)

    total_due = money(
        outstanding_interest
        + outstanding_charges
        + outstanding_principal
    )

    total_recovered = money(
        interest_recovered
        + charges_recovered
        + principal_recovered
    )

    surplus_refund = remaining
    deficit = money(total_due - total_recovered)

    refund_deadline = auction_date + timedelta(days=30)

    if surplus_refund > ZERO:
        status = "SURPLUS_REFUND_DUE"
    elif deficit > ZERO:
        status = "DEFICIT_RECOVERY_DUE"
    else:
        status = "SETTLED"

    return {
        "reserve_price": reserve_price,
        "sale_proceeds": sale_proceeds,
        "auction_expenses": auction_expenses,
        "net_proceeds": money(sale_proceeds - auction_expenses),
        "interest_recovered": interest_recovered,
        "charges_recovered": charges_recovered,
        "principal_recovered": principal_recovered,
        "total_recovered": total_recovered,
        "surplus_refund": surplus_refund,
        "surplus": surplus_refund,
        "deficit": deficit,
        "auction_date": auction_date,
        "refund_deadline": refund_deadline,
        "status": status
    }
