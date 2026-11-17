
from decimal import Decimal, ROUND_HALF_UP

from src.loan_sanction import get_interest_rate, MAX_CUSTOMER_LIMIT


MAX_CURRENT_LTV = Decimal("60")
MAX_TOPUP_LTV = Decimal("70")


def money(value):
    """Convert value to Decimal and round to two decimal places."""
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def calculate_top_up(
    loan_id,
    customer_id,
    current_principal,
    accrued_interest,
    fine_weight,
    current_gold_price,
    scheme,
    requested_amount=None,
    total_customer_principal=None,
    round_ltv=False
):
    # 1. Validate inputs
    if not loan_id:
        raise ValueError("Loan ID is required")

    if not customer_id:
        raise ValueError("Customer ID is required")

    if not scheme:
        raise ValueError("Loan scheme is required")

    principal = money(current_principal)
    interest = money(accrued_interest)
    weight = Decimal(str(fine_weight))
    gold_price = money(current_gold_price)

    if principal <= 0:
        raise ValueError("Current principal must be greater than zero")

    if interest < 0:
        raise ValueError("Accrued interest cannot be negative")

    if weight <= 0:
        raise ValueError("Fine weight must be greater than zero")

    if gold_price <= 0:
        raise ValueError("Gold price must be greater than zero")

    # 2. Calculate collateral value
    collateral_value = money(weight * gold_price)

    if collateral_value <= 0:
        raise ValueError("Collateral value must be greater than zero")

    current_exposure = money(principal + interest)

    # 3. Calculate CURRENT LTV
    current_ltv_raw = (
        current_exposure / collateral_value
    ) * Decimal("100")

    current_ltv = current_ltv_raw.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    check_ltv = current_ltv if round_ltv else current_ltv_raw

    if check_ltv > MAX_CURRENT_LTV:
        raise ValueError(
            f"Top-up not allowed. Current LTV is "
            f"{check_ltv}%, exceeding 60%."
        )

    # 4. Calculate maximum top-up at 70% LTV
    maximum_allowed_exposure = money(
        collateral_value * MAX_TOPUP_LTV / Decimal("100")
    )

    maximum_topup = money(
        maximum_allowed_exposure - current_exposure
    )

    if maximum_topup <= 0:
        raise ValueError("No top-up amount is available")

    # 5. Apply Rs. 50 lakh customer principal limit
    if total_customer_principal is None:
        customer_principal = principal
    else:
        customer_principal = money(total_customer_principal)

    if customer_principal < 0:
        raise ValueError("Customer principal cannot be negative")

    if customer_principal > MAX_CUSTOMER_LIMIT:
        raise ValueError(
            "Customer's existing principal exceeds Rs. 50 lakh"
        )

    customer_limit_remaining = money(
        MAX_CUSTOMER_LIMIT - customer_principal
    )

    maximum_topup = min(
        maximum_topup,
        customer_limit_remaining
    )

    if maximum_topup <= 0:
        raise ValueError(
            "Top-up not allowed. Customer has reached "
            "the Rs. 50 lakh principal limit."
        )

    # 6. Determine requested amount
    if requested_amount is None or (
        isinstance(requested_amount, str)
        and requested_amount.strip().upper() == "MAX"
    ):
        topup_amount = maximum_topup
    else:
        topup_amount = money(requested_amount)

    if topup_amount <= 0:
        raise ValueError(
            "Requested top-up amount must be greater than zero"
        )

    if topup_amount > maximum_topup:
        raise ValueError(
            f"Requested top-up exceeds maximum eligible amount "
            f"of Rs. {maximum_topup}"
        )

    # 7. Calculate resulting LTV
    new_exposure = money(current_exposure + topup_amount)

    resulting_ltv_raw = (
        new_exposure / collateral_value
    ) * Decimal("100")

    resulting_ltv = resulting_ltv_raw.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    check_resulting_ltv = resulting_ltv if round_ltv else resulting_ltv_raw

    if check_resulting_ltv > MAX_TOPUP_LTV:
        raise ValueError(
            "Top-up rejected. Resulting LTV exceeds 70%."
        )

    # 8. Calculate interest rate
    rate = get_interest_rate(
        resulting_ltv,
        scheme
    )

    # 9. Return top-up details
    return {
        "parent_loan_id": loan_id,
        "customer_id": customer_id,
        "topup_amount": topup_amount,
        "top_up_amount": topup_amount,
        "collateral_value": collateral_value,
        "current_exposure": current_exposure,
        "current_ltv_pct": current_ltv,
        "resulting_ltv_pct": resulting_ltv,
        "maximum_topup": maximum_topup,
        "rate_pct": rate,
        "scheme": scheme,
        "loan_type": "TOP_UP_SEPARATE_LINE"
    }
