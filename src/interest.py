
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
import calendar


DAYS_IN_YEAR = Decimal("365")
LATE_RATE = Decimal("2")


def to_decimal(value):
    return Decimal(str(value))


def to_date(value):

    if isinstance(value, date):
        return value

    return datetime.strptime(
        str(value), "%Y-%m-%d"
    ).date()


def round_money(value):

    return to_decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# BR-04: Simple interest calculation
def calculate_simple_interest(
    principal,
    annual_rate,
    start_date,
    end_date
):

    principal = to_decimal(principal)
    annual_rate = to_decimal(annual_rate)

    start_date = to_date(start_date)
    end_date = to_date(end_date)

    if principal < 0 or annual_rate < 0:
        raise ValueError("Principal and rate cannot be negative")

    if end_date < start_date:
        raise ValueError("End date cannot be before start date")

    days = (end_date - start_date).days

    interest = (
        principal * annual_rate * Decimal(days)
        / (Decimal("100") * DAYS_IN_YEAR)
    )

    return round_money(interest)


# BR-04: Additional interest on unpaid interest
def calculate_late_penalty(
    unpaid_interest,
    due_date,
    payment_date
):

    unpaid_interest = to_decimal(unpaid_interest)

    due_date = to_date(due_date)
    payment_date = to_date(payment_date)

    if unpaid_interest < 0:
        raise ValueError("Unpaid interest cannot be negative")

    if payment_date < due_date:
        raise ValueError("Payment date cannot be before due date")

    days_late = (payment_date - due_date).days

    penalty = (
        unpaid_interest * LATE_RATE * Decimal(days_late)
        / (Decimal("100") * DAYS_IN_YEAR)
    )

    return round_money(penalty)


# Calculate monthly billing dates
def get_monthly_due_dates(
    sanction_date,
    end_date
):

    sanction_date = to_date(sanction_date)
    end_date = to_date(end_date)

    if end_date < sanction_date:
        raise ValueError("End date cannot precede sanction date")

    due_dates = []

    original_day = sanction_date.day

    year = sanction_date.year
    month = sanction_date.month

    while True:

        month += 1

        if month > 12:
            month = 1
            year += 1

        last_day = calendar.monthrange(year, month)[1]

        due_day = min(original_day, last_day)

        due_date = date(year, month, due_day)

        if due_date > end_date:
            break

        due_dates.append(due_date)

    return due_dates


# Calculate interest for a loan
def calculate_loan_interest(
    principal,
    annual_rate,
    sanction_date,
    as_of_date,
    interest_paid_upto,
    scheme,
    maturity_date=None
):

    sanction_date = to_date(sanction_date)
    as_of_date = to_date(as_of_date)
    interest_paid_upto = to_date(interest_paid_upto)

    scheme = scheme.upper()

    if scheme not in [
        "BULLET_6M",
        "BULLET_12M",
        "MONTHLY_12M"
    ]:
        raise ValueError("Invalid loan scheme")

    if as_of_date < sanction_date:
        raise ValueError("Date cannot precede sanction date")

    if interest_paid_upto < sanction_date:
        raise ValueError("Interest paid date cannot precede sanction")

    if interest_paid_upto > as_of_date:
        raise ValueError("Interest paid date cannot be in the future")

    principal = to_decimal(principal)
    annual_rate = to_decimal(annual_rate)

    if scheme == "MONTHLY_12M":

        # Interest accrued since the last interest payment
        accrued_interest = calculate_simple_interest(
            principal,
            annual_rate,
            interest_paid_upto,
            as_of_date
        )

        due_dates = get_monthly_due_dates(
            sanction_date,
            as_of_date
        )

        return {
            "scheme": scheme,
            "accrued_interest": accrued_interest,
            "monthly_due_dates": due_dates
        }

    # Bullet schemes
    if maturity_date is None:
        raise ValueError("Maturity date is required for bullet loans")

    maturity_date = to_date(maturity_date)

    # Interest to maturity
    maturity_end = min(as_of_date, maturity_date)

    interest_to_maturity = calculate_simple_interest(
        principal,
        annual_rate,
        interest_paid_upto,
        maturity_end
    )

    # Interest after maturity, at the same rate
    post_maturity_interest = Decimal("0.00")

    if as_of_date > maturity_date:

        post_start = max(interest_paid_upto, maturity_date)

        post_maturity_interest = calculate_simple_interest(
            principal,
            annual_rate,
            post_start,
            as_of_date
        )

    return {
        "scheme": scheme,
        "interest_to_maturity": interest_to_maturity,
        "post_maturity_interest": post_maturity_interest,
        "total_interest": round_money(
            interest_to_maturity + post_maturity_interest
        )
    }
