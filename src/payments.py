
from decimal import Decimal, ROUND_HALF_UP


ZERO = Decimal("0.00")


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def apply_payment(
    payment_amount,
    overdue_penalty,
    outstanding_interest,
    outstanding_charges,
    principal
):
    """
    Allocate customer payment in this order:
    1. Overdue interest penalty
    2. Interest
    3. Charges
    4. Principal
    """

    payment_amount = money(payment_amount)
    overdue_penalty = money(overdue_penalty)
    outstanding_interest = money(outstanding_interest)
    outstanding_charges = money(outstanding_charges)
    principal = money(principal)

    values = {
        "payment amount": payment_amount,
        "overdue penalty": overdue_penalty,
        "outstanding interest": outstanding_interest,
        "outstanding charges": outstanding_charges,
        "principal": principal
    }

    for name, value in values.items():
        if value < ZERO:
            raise ValueError(f"{name} cannot be negative")

    if payment_amount <= ZERO:
        raise ValueError("Payment must be greater than zero")

    remaining = payment_amount

    # 1. Pay overdue penalty
    penalty_paid = min(remaining, overdue_penalty)
    remaining -= penalty_paid
    overdue_penalty -= penalty_paid

    # 2. Pay outstanding interest
    interest_paid = min(remaining, outstanding_interest)
    remaining -= interest_paid
    outstanding_interest -= interest_paid

    # 3. Pay outstanding charges
    charges_paid = min(remaining, outstanding_charges)
    remaining -= charges_paid
    outstanding_charges -= charges_paid

    # 4. Pay principal
    principal_paid = min(remaining, principal)
    remaining -= principal_paid
    principal -= principal_paid

    return {
        "payment_received": payment_amount,
        "penalty_paid": penalty_paid,
        "interest_paid": interest_paid,
        "charges_paid": charges_paid,
        "principal_paid": principal_paid,
        "remaining_penalty": overdue_penalty,
        "remaining_interest": outstanding_interest,
        "remaining_charges": outstanding_charges,
        "remaining_principal": principal,
        "excess_payment": remaining
    }

