
from decimal import Decimal, ROUND_HALF_UP

PROCESSING_FEE_RATE = Decimal("0.005")
MIN_PROCESSING_FEE = Decimal("100.00")
VALUATION_FEE_PER_PACKET = Decimal("50.00")
GST_RATE = Decimal("0.18")


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def calculate_fees(loan_amount, number_of_packets):
    loan_amount = Decimal(str(loan_amount))
    number_of_packets = int(number_of_packets)

    if loan_amount <= 0:
        raise ValueError("Loan amount must be greater than zero")

    if number_of_packets <= 0:
        raise ValueError("At least one packet is required")

    processing_fee = money(
        max(loan_amount * PROCESSING_FEE_RATE, MIN_PROCESSING_FEE)
    )

    valuation_fee = money(
        VALUATION_FEE_PER_PACKET * number_of_packets
    )

    subtotal = processing_fee + valuation_fee
    gst = money(subtotal * GST_RATE)
    total_charges = subtotal + gst

    return {
        "processing_fee": processing_fee,
        "valuation_fee": valuation_fee,
        "subtotal": subtotal,
        "gst": gst,
        "total_charges": total_charges
    }
