
from decimal import Decimal, ROUND_HALF_UP


# Loan limits
MIN_LOAN_AMOUNT = Decimal("10000")
MAX_CUSTOMER_LIMIT = Decimal("5000000")
MAX_LTV = Decimal("75")


# Interest rates
INTEREST_BANDS = [
    (Decimal("50"), Decimal("12")),
    (Decimal("65"), Decimal("15")),
    (Decimal("75"), Decimal("18"))
]

VALID_SCHEMES = [
    "BULLET_6M",
    "MONTHLY_12M",
    "BULLET_12M"
]


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def get_interest_rate(ltv, scheme):
    """
    Select the interest rate based on sanction LTV.
    BULLET_12M has an additional 1% loading.
    """

    ltv = Decimal(str(ltv))

    if ltv <= 50:
        rate = Decimal("12")
    elif ltv <= 65:
        rate = Decimal("15")
    elif ltv <= 75:
        rate = Decimal("18")
    else:
        raise ValueError("LTV exceeds the permitted 75% limit")

    if scheme == "BULLET_12M":
        rate += Decimal("1")

    return rate


def sanction_loan(
    customer_id,
    packet_id,
    requested_amount,
    valuation,
    existing_customer_principal,
    scheme
):
    """
    Check loan eligibility and calculate the sanction details.

    existing_customer_principal:
    Total existing principal for this customer across packets.
    """

    requested_amount = money(requested_amount)
    valuation = money(valuation)
    existing_customer_principal = money(
        existing_customer_principal
    )

    scheme = str(scheme).strip().upper()

    # Validate customer and packet
    if not customer_id or not packet_id:
        raise ValueError("Customer ID and Packet ID are required")

    # Validate scheme
    if scheme not in VALID_SCHEMES:
        raise ValueError("Invalid loan scheme")

    # Validate amounts
    if requested_amount < MIN_LOAN_AMOUNT:
        raise ValueError("Minimum loan amount is Rs. 10,000")

    if valuation <= 0:
        raise ValueError("Gold valuation must be greater than zero")

    if existing_customer_principal < 0:
        raise ValueError("Existing principal cannot be negative")

    if existing_customer_principal + requested_amount > MAX_CUSTOMER_LIMIT:
        raise ValueError("Customer's Rs. 50 lakh loan limit exceeded")

    # Calculate maximum eligible loan
    eligible_amount = money(
        valuation * Decimal("0.75")
    )

    # Check LTV eligibility
    if requested_amount > eligible_amount:
        raise ValueError("Requested loan exceeds 75% LTV limit")

    # Calculate sanction LTV
    ltv = (
        requested_amount / valuation
    ) * Decimal("100")

    # Calculate interest rate
    interest_rate = get_interest_rate(ltv, scheme)

    return {
        "customer_id": customer_id,
        "packet_id": packet_id,
        "scheme": scheme,
        "valuation": valuation,
        "eligible_amount": eligible_amount,
        "sanctioned_amount": requested_amount,
        "ltv_pct": ltv.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        ),
        "rate_pct": interest_rate,
        "total_customer_principal": (
            existing_customer_principal + requested_amount
        )
    }
