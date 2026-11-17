
from copy import deepcopy
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from datetime import date, timedelta
from pathlib import Path
import calendar
import pandas as pd

from src.gold_valuation import (
    calculate_packet_valuation,
    calculate_net_weight,
    calculate_fine_weight,
)
from src.loan_sanction import sanction_loan, get_interest_rate
from src.interest import calculate_simple_interest, calculate_late_penalty
from src.payments import apply_payment
from src.fees import calculate_fees
from src.auction import settle_auction
from src.top_up import calculate_top_up
from src.part_release import process_part_release

from src.ltv_monitor import (
    calculate_ltv,
    update_ltv_monitoring,
    cure_margin_call,
    is_business_day,
)


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


# =========================================================
# COMMON HELPER FUNCTIONS
# =========================================================

def D(value):
    return Decimal(str(value))


def as_date(value):
    if isinstance(value, date):
        return value

    return date.fromisoformat(str(value)[:10])


def money(value):
    return D(value).quantize(D("0.01"))


def add_months(day, months):
    month_index = day.month - 1 + months

    year = day.year + month_index // 12
    month = month_index % 12 + 1

    day_number = min(
        day.day,
        calendar.monthrange(year, month)[1],
    )

    return date(year, month, day_number)


def get_price(gold_prices, day):
    rows = gold_prices.copy()

    rows["_date"] = pd.to_datetime(
        rows["price_date"].astype(str).str[:10]
    )

    rows = rows[
        rows["_date"] <= pd.Timestamp(day)
    ]

    if rows.empty:
        raise ValueError(
            f"No gold price available for {day}"
        )

    rows = rows.sort_values("_date")

    return D(
        rows.iloc[-1]["price_22k_per_gram"]
    )


# =========================================================
# INITIALIZE ENGINE STATE
# =========================================================

def build_opening_pledge_card(row, items_df):
    loan_id = str(row["loan_id"])
    packet_id = str(row["packet_id"])
    sanction_date = str(row["sanction_date"])[:10]
    principal = money(row["principal"])
    rate_pct = money(row["rate_pct"])
    avg_price = money(row["avg_price_at_sanction"])
    valuation = money(row["valuation_at_sanction"])
    eligible_amount = money((valuation * Decimal("0.75")).quantize(Decimal("1"), rounding=ROUND_DOWN))
    ltv_pct = ((principal / valuation) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    pkt_items = items_df[
        (items_df["packet_id"].astype(str) == packet_id) &
        (items_df["pledged_on"].astype(str).str[:10] <= sanction_date)
    ]
    net_weight_g = Decimal("0.000")
    fine_weight_g = Decimal("0.000")
    accepted_items = []
    for _, it in pkt_items.iterrows():
        p = int(it["purity_karat"])
        if p in (18, 20, 22):
            net = calculate_net_weight(it["gross_weight_g"], it["stone_weight_g"])
            fine = calculate_fine_weight(net, p)
            net_weight_g += net
            fine_weight_g += fine
            accepted_items.append(str(it["item_id"]))

    fees = calculate_fees(principal, 1)
    return {
        "loan_id": loan_id,
        "packet_id": packet_id,
        "accepted_items": ";".join(accepted_items),
        "net_weight_g": net_weight_g.quantize(Decimal("0.001")),
        "fine_weight_g": fine_weight_g.quantize(Decimal("0.001")),
        "avg_price": avg_price,
        "valuation": valuation,
        "eligible_amount": eligible_amount,
        "principal": principal,
        "ltv_pct": ltv_pct,
        "rate_pct": rate_pct,
        "processing_fee": fees["processing_fee"],
        "valuation_charge": fees["valuation_fee"],
        "gst": fees["gst"],
    }


def initialize_state(datasets):

    loans = {}

    for _, row in datasets["Opening Loans"].iterrows():

        loan_id = str(row["loan_id"])
        pledge_card = build_opening_pledge_card(row, datasets["Items"])

        loans[loan_id] = {
            "loan_id": loan_id,
            "packet_id": str(row["packet_id"]),
            "customer_id": str(row["customer_id"]),
            "scheme": str(row["scheme"]),
            "sanction_date": as_date(row["sanction_date"]),
            "principal": money(row["principal"]),
            "rate_pct": D(row["rate_pct"]),
            "interest_paid_upto": as_date(
                row["interest_paid_upto"]
            ),
            "maturity_date": as_date(row["maturity_date"]),
            "status": str(row["status"]),
            "accrued_interest": D("0"),
            "charges": D("0"),
            "penalty": D("0"),
            "interest_due": D("0"),
            "margin_state": {},
            "released_items": set(),
            "payments": [],
            "pledge_card": pledge_card,
        }

    return {
        "loans": loans,
        "items": datasets["Items"].copy(),
        "customers": datasets["Customers"].copy(),
        "packets": datasets["Packets"].copy(),
        "gold_prices": datasets["Gold Prices"].copy(),

        "holidays": {
            as_date(x)
            for x in datasets["Holidays"]["holiday_date"]
        },

        "statements": [],
        "pledge_cards": [],
        "auction_notices": [],
        "auction_settlements": [],
        "daily_ltv": [],
        "events": [],
    }


# =========================================================
# CUSTOMER AND GOLD WEIGHT HELPERS
# =========================================================

def customer_principal(state, customer_id):

    return sum(
        (
            loan["principal"]
            for loan in state["loans"].values()
            if loan["customer_id"] == customer_id
            and loan["status"] not in (
                "CLOSED",
                "AUCTIONED",
            )
        ),
        D("0"),
    )


def get_fine_weight(state, packet_id, day):

    items = state["items"]

    released_ids = set().union(
        *[
            loan["released_items"]
            for loan in state["loans"].values()
            if loan["packet_id"] == packet_id
        ]
    )

    active = items[
        (items["packet_id"] == packet_id)
        & (
            items["pledged_on"].astype(str).str[:10]
            <= day.isoformat()
        )
        & (
            ~items["item_id"].isin(released_ids)
        )
    ]

    total = D("0")

    for _, item in active.iterrows():

        purity = int(item["purity_karat"])

        if purity not in (18, 20, 22):
            continue

        net = calculate_net_weight(
            item["gross_weight_g"],
            item["stone_weight_g"],
        )

        total += calculate_fine_weight(
            net,
            purity,
        )

    return total


# =========================================================
# INTEREST CALCULATION
# =========================================================

def calculate_interest_balance(loan, day):

    start = max(
        loan["interest_paid_upto"],
        loan["sanction_date"],
    )

    if day <= start:
        return D("0")

    return calculate_simple_interest(
        loan["principal"],
        loan["rate_pct"],
        start,
        day,
    )


# =========================================================
# MARGIN CALL CURE INTEGRATION
# =========================================================

def try_cure_loan_margin_call(
    state,
    loan,
    day,
    accrued_interest=None,
):
    """
    Attempt to cure an active margin call.

    Cure conditions:
    1. A margin call must already be active.
    2. Cure must happen on or before the deadline.
    3. Current LTV must be 75% or below.

    The collateral weight is always recalculated from
    the dataset. This prevents adding the same item twice.
    """

    margin_state = loan["margin_state"]

    if not margin_state.get("margin_call_active", False):
        return False

    deadline = margin_state.get("cure_deadline")

    if deadline is None:
        return False

    if day > as_date(deadline):
        return False

    if accrued_interest is None:
        interest = calculate_interest_balance(
            loan,
            day,
        )
    else:
        interest = D(accrued_interest)

    price = get_price(
        state["gold_prices"],
        day,
    )

    weight = get_fine_weight(
        state,
        loan["packet_id"],
        day,
    )

    gold_value = weight * price

    if gold_value <= 0:
        return False

    # Use exact precision for the cure decision.
    current_ltv = (
        (
            loan["principal"]
            + interest
        )
        / gold_value
    ) * D("100")

    if current_ltv > D("75"):
        return False

    loan["margin_state"] = cure_margin_call(
        margin_state,
        current_ltv,
        day,
    )

    return True


# =========================================================
# EVENT RECORDING
# =========================================================

def record_event(state, command, success, message):

    state["events"].append({
        "command": command,
        "success": bool(success),
        "message": str(message),
    })


# =========================================================
# LOAN SANCTION
# =========================================================

def execute_sanction(state, parts):

    _, loan_id, packet_id, scheme, amount_text, date_text = parts

    day = as_date(date_text)

    if loan_id in state["loans"]:
        raise ValueError("Loan ID already exists")

    packet = state["packets"][
        state["packets"]["packet_id"] == packet_id
    ]

    if packet.empty:
        raise ValueError("Packet not found")

    customer_id = str(
        packet.iloc[0]["customer_id"]
    )

    valuation = calculate_packet_valuation(
        packet_id,
        state["items"],
        state["gold_prices"],
        day.isoformat(),
    )

    amount = (
        valuation["eligible_amount"]
        if amount_text.upper() == "MAX"
        else D(amount_text)
    )

    result = sanction_loan(
        customer_id,
        packet_id,
        amount,
        valuation["valuation"],
        customer_principal(
            state,
            customer_id,
        ),
        scheme,
    )

    fees = calculate_fees(amount, 1)

    maturity_months = (
        6 if scheme == "BULLET_6M" else 12
    )

    maturity = add_months(
        day,
        maturity_months,
    )

    sanctioned_amount = money(amount)
    ltv_pct = ((sanctioned_amount / valuation["valuation"]) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    pledge_card = {
        "loan_id": loan_id,
        "packet_id": packet_id,
        "accepted_items": ";".join(valuation["accepted_items"]),
        "net_weight_g": valuation["net_weight_g"].quantize(Decimal("0.001")),
        "fine_weight_g": valuation["fine_weight_g"].quantize(Decimal("0.001")),
        "avg_price": money(valuation["avg_price"]),
        "valuation": money(valuation["valuation"]),
        "eligible_amount": money(valuation["eligible_amount"]),
        "principal": sanctioned_amount,
        "ltv_pct": ltv_pct,
        "rate_pct": money(result["rate_pct"]),
        "processing_fee": fees["processing_fee"],
        "valuation_charge": fees["valuation_fee"],
        "gst": fees["gst"],
    }

    state["loans"][loan_id] = {
        "loan_id": loan_id,
        "packet_id": packet_id,
        "customer_id": customer_id,
        "scheme": scheme,
        "sanction_date": day,
        "principal": sanctioned_amount,
        "rate_pct": result["rate_pct"],
        "interest_paid_upto": day,
        "maturity_date": maturity,
        "status": "ACTIVE",
        "accrued_interest": D("0"),
        "charges": fees["total_charges"],
        "penalty": D("0"),
        "interest_due": D("0"),
        "margin_state": {},
        "released_items": set(),
        "payments": [],
        "pledge_card": pledge_card,
    }


# =========================================================
# PAYMENT PROCESSING
# =========================================================

def execute_payment(state, parts):

    _, loan_id, date_text, amount_text = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["status"] in ("CLOSED", "AUCTIONED"):
        raise ValueError("Loan is not open")

    interest = calculate_interest_balance(
        loan,
        day,
    )

    loan["accrued_interest"] = interest

    # Check for monthly overdue interest penalty
    if loan["scheme"] == "MONTHLY_12M":
        sanction_day = loan["sanction_date"].day
        penalty = Decimal("0.00")
        curr = loan["interest_paid_upto"]
        y, m = curr.year, curr.month
        while True:
            m += 1
            if m > 12:
                m = 1
                y += 1
            last_d = calendar.monthrange(y, m)[1]
            due_d = date(y, m, min(sanction_day, last_d))
            if due_d >= day:
                break
            cycle_interest = calculate_simple_interest(loan["principal"], loan["rate_pct"], curr, due_d)
            penalty += calculate_late_penalty(cycle_interest, due_d, day)
            curr = due_d
        loan["penalty"] = money(loan.get("penalty", Decimal("0.00")) + penalty)

    if amount_text == "INTEREST_DUE":

        amount = interest + loan["penalty"]

    elif amount_text == "FULL":

        amount = (
            loan["principal"]
            + interest
            + loan["charges"]
            + loan["penalty"]
        )

    else:
        amount = D(amount_text)

    result = apply_payment(
        amount,
        loan["penalty"],
        interest,
        loan["charges"],
        loan["principal"],
    )

    loan["penalty"] = result["remaining_penalty"]

    loan["accrued_interest"] = (
        result["remaining_interest"]
    )

    loan["charges"] = result["remaining_charges"]

    loan["principal"] = result["remaining_principal"]

    if loan["accrued_interest"] == 0:
        loan["interest_paid_upto"] = day

    if (
        loan["principal"] == 0
        and loan["accrued_interest"] == 0
        and loan["charges"] == 0
        and loan["penalty"] == 0
    ):
        loan["status"] = "CLOSED"

    # A full settlement closes the loan.
    # Otherwise, check whether the payment cured
    # an existing margin call.
    if loan["status"] != "CLOSED":

        try_cure_loan_margin_call(
            state,
            loan,
            day,
            accrued_interest=loan["accrued_interest"],
        )

    loan["payments"].append({
        "date": day.isoformat(),
        "amount": amount,
        "result": result,
    })


# =========================================================
# TOP-UP PROCESSING
# =========================================================

def execute_top_up(state, parts):

    _, loan_id, date_text, amount_text = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["status"] in ("CLOSED", "AUCTIONED"):
        raise ValueError("Loan is not open")

    price = get_price(
        state["gold_prices"],
        day,
    )

    weight = get_fine_weight(
        state,
        loan["packet_id"],
        day,
    )

    interest = calculate_interest_balance(
        loan,
        day,
    )

    requested = (
        None
        if amount_text.upper() == "MAX"
        else D(amount_text)
    )

    result = calculate_top_up(
        loan_id=loan_id,
        customer_id=loan["customer_id"],
        current_principal=loan["principal"],
        accrued_interest=interest,
        fine_weight=weight,
        current_gold_price=price,
        scheme=loan["scheme"],
        requested_amount=requested,
        total_customer_principal=customer_principal(
            state,
            loan["customer_id"],
        ),
        round_ltv=True,
    )

    topup_amt = result.get("top_up_amount", result.get("topup_amount"))
    new_id = (
        f"{loan_id}-TU-1"
    )

    state["loans"][new_id] = {
        "loan_id": new_id,
        "packet_id": loan["packet_id"],
        "customer_id": loan["customer_id"],
        "scheme": loan["scheme"],
        "sanction_date": day,
        "principal": money(topup_amt),
        "rate_pct": result["rate_pct"],
        "interest_paid_upto": day,
        "maturity_date": loan["maturity_date"],
        "status": "ACTIVE",
        "accrued_interest": D("0"),
        "charges": D("0"),
        "penalty": D("0"),
        "interest_due": D("0"),
        "margin_state": {},
        "released_items": set(),
        "payments": [],
    }


# =========================================================
# PART RELEASE PROCESSING
# =========================================================

def execute_part_release(state, parts):

    _, loan_id, date_text, item_text = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["status"] in ("CLOSED", "AUCTIONED"):
        raise ValueError(
            "Cannot release gold from a closed loan"
        )

    item_ids = item_text.split(";")

    price = get_price(
        state["gold_prices"],
        day,
    )

    items = state["items"][
        (state["items"]["packet_id"] == loan["packet_id"])
        & (
            state["items"]["pledged_on"].astype(str).str[:10]
            <= day.isoformat()
        )
        & (
            ~state["items"]["item_id"].isin(
                loan["released_items"]
            )
        )
    ].copy()

    interest = calculate_interest_balance(
        loan,
        day,
    )

    result = process_part_release(
        loan["packet_id"],
        items,
        item_ids,
        loan["principal"],
        interest,
        price,
        day.isoformat(),
    )

    released_ids = {
        item["item_id"]
        for item in result["released_items"]
    }

    loan["released_items"].update(released_ids)

    loan["charges"] += result["total_release_fees"]


# =========================================================
# AUCTION PROCESSING
# =========================================================

def execute_auction(state, parts):

    _, loan_id, date_text, proceeds_text = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["status"] == "CLOSED":
        raise ValueError(
            "Closed loan cannot be auctioned"
        )

    if loan["status"] == "AUCTIONED":
        raise ValueError(
            "Loan has already been auctioned"
        )

    price = get_price(
        state["gold_prices"],
        day,
    )

    weight = get_fine_weight(
        state,
        loan["packet_id"],
        day,
    )

    gold_value = weight * price

    # BULLET dues at auction = principal + interest to maturity + interest after maturity (same rate) + 2% p.a. on the unpaid maturity interest from maturity.
    if loan["scheme"] in ("BULLET_6M", "BULLET_12M") and day > loan["maturity_date"]:
        int_to_maturity = calculate_simple_interest(
            loan["principal"],
            loan["rate_pct"],
            loan["interest_paid_upto"],
            loan["maturity_date"],
        )
        int_post_maturity = calculate_simple_interest(
            loan["principal"],
            loan["rate_pct"],
            loan["maturity_date"],
            day,
        )
        late_penal = calculate_late_penalty(
            int_to_maturity,
            loan["maturity_date"],
            day,
        )
        total_interest = money(int_to_maturity + int_post_maturity + late_penal)
    else:
        total_interest = money(calculate_interest_balance(loan, day) + loan.get("penalty", Decimal("0.00")))

    result = settle_auction(
        gold_value,
        D(proceeds_text),
        total_interest,
        loan["charges"],
        loan["principal"],
        day.isoformat(),
    )

    loan["status"] = "AUCTIONED"
    loan["principal"] = Decimal("0.00")
    loan["accrued_interest"] = Decimal("0.00")
    loan["charges"] = Decimal("0.00")
    loan["penalty"] = Decimal("0.00")

    state["auction_settlements"].append({
        "loan_id": loan_id,
        "auction_date": day.isoformat(),
        "reserve_price": result["reserve_price"],
        "sale_proceeds": result["sale_proceeds"],
        "auction_expenses": result["auction_expenses"],
        "interest_recovered": result["interest_recovered"],
        "charges_recovered": result["charges_recovered"],
        "principal_recovered": result["principal_recovered"],
        "surplus": result["surplus"],
        "deficit": result["deficit"],
        "status": result["status"],
    })


# =========================================================
# ADD GOLD PROCESSING
# =========================================================

def execute_add_gold(state, parts):

    _, loan_id, date_text, item_id = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["status"] in ("CLOSED", "AUCTIONED"):
        raise ValueError(
            "Cannot add gold to a closed loan"
        )

    match = state["items"][
        state["items"]["item_id"] == item_id
    ]

    if match.empty:
        raise ValueError("Gold item not found")

    item = match.iloc[0]

    if str(item["packet_id"]) == loan["packet_id"]:

        pledged_date = as_date(item["pledged_on"])

        if pledged_date == day:

            # This item is already present in the dataset.
            # get_fine_weight() automatically includes it
            # on and after its pledged date.
            # Do not add its weight a second time.

            try_cure_loan_margin_call(
                state,
                loan,
                day,
            )

            return

        raise ValueError(
            "Item already belongs to this packet"
        )

    raise ValueError(
        "Gold item belongs to another packet. "
        "A valid collateral transfer must be recorded first."
    )


# =========================================================
# LOAN RENEWAL
# =========================================================

def execute_renew(state, parts):

    _, loan_id, date_text = parts

    day = as_date(date_text)

    if loan_id not in state["loans"]:
        raise ValueError("Loan not found")

    loan = state["loans"][loan_id]

    if loan["scheme"] not in (
        "BULLET_6M",
        "BULLET_12M",
    ):
        raise ValueError(
            "Only bullet loans can be renewed"
        )

    if loan["status"] in ("CLOSED", "AUCTIONED"):
        raise ValueError(
            "Closed or auctioned loans cannot be renewed"
        )

    if day != loan["maturity_date"]:
        raise ValueError(
            "Renewal is allowed only on the maturity date"
        )

    interest = calculate_interest_balance(
        loan,
        day,
    )

    if interest > 0:
        raise ValueError(
            "Outstanding interest must be paid before renewal"
        )

    price = get_price(
        state["gold_prices"],
        day,
    )

    weight = get_fine_weight(
        state,
        loan["packet_id"],
        day,
    )

    ltv = calculate_ltv(
        loan["principal"],
        interest,
        weight,
        price,
    )

    if ltv > D("75"):
        raise ValueError(
            "Renewal not allowed. LTV exceeds 75%"
        )

    loan["rate_pct"] = get_interest_rate(
        ltv,
        loan["scheme"],
    )

    months = (
        6 if loan["scheme"] == "BULLET_6M" else 12
    )

    loan["maturity_date"] = add_months(
        day,
        months,
    )

    loan["interest_paid_upto"] = day
    loan["accrued_interest"] = D("0")
    loan["status"] = "ACTIVE"


# =========================================================
# DAILY LTV MONITORING
# =========================================================

def run_daily_job(state, day):

    is_biz = is_business_day(day, state["holidays"])

    price = get_price(
        state["gold_prices"],
        day,
    )

    for loan in list(state["loans"].values()):

        if loan["status"] in ("CLOSED", "AUCTIONED"):
            continue

        interest = calculate_interest_balance(
            loan,
            day,
        )

        loan["accrued_interest"] = interest

        weight = get_fine_weight(
            state,
            loan["packet_id"],
            day,
        )

        market_value = money(weight * price)

        ltv = calculate_ltv(
            loan["principal"],
            interest,
            weight,
            price,
        )

        loan["margin_state"] = update_ltv_monitoring(
            loan["margin_state"],
            day,
            ltv,
            state["holidays"],
        )

        if is_biz:
            streak = loan["margin_state"].get("consecutive_breach_days", 0)
            is_margin_call = loan["margin_state"].get("margin_call_active", False)
            if is_margin_call:
                flag = "MARGIN_CALL"
            elif ltv > Decimal("75.00"):
                flag = "ABOVE_75"
            else:
                flag = "NONE"

            state["daily_ltv"].append({
                "date": day.isoformat(),
                "loan_id": loan["loan_id"],
                "principal": money(loan["principal"]),
                "accrued_interest": money(interest),
                "market_value": market_value,
                "ltv_pct": ltv,
                "above_75_streak": streak,
                "flag": flag,
            })


# =========================================================
# MAIN COMMAND PROCESSOR
# =========================================================

def process_commands(datasets, command_file=None):

    state = initialize_state(datasets)

    if command_file is None:
        command_file = DATA_DIR / "commands.txt"

    commands = []

    with open(
        command_file,
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            line = line.strip()

            if not line or line.startswith("#"):
                continue

            commands.append(line)

    dated_commands = []

    date_index = {
        "SANCTION": 5,
        "PAYMENT": 2,
        "RENEW": 2,
        "AUCTION": 2,
        "ADD_GOLD": 2,
        "TOP_UP": 2,
        "PART_RELEASE": 2,
        "PRINT_STATEMENT": 2,
    }

    for command in commands:

        parts = command.split("|")

        if parts[0].startswith("LOAD_"):
            continue

        if parts[0] in date_index:

            command_date = as_date(
                parts[date_index[parts[0]]]
            )

        else:
            command_date = date(2026, 9, 29)

        dated_commands.append(
            (command_date, command)
        )

    # Stable sorting preserves original command order
    # when multiple commands have the same date.

    dated_commands.sort(
        key=lambda x: x[0]
    )

    start = date(2026, 8, 1)
    end = date(2026, 9, 29)

    command_index = 0
    current = start

    while current <= end:

        # Execute commands before the daily job.

        while (
            command_index < len(dated_commands)
            and dated_commands[command_index][0] == current
        ):

            command = dated_commands[command_index][1]

            parts = command.split("|")

            try:

                if parts[0] == "SANCTION":

                    execute_sanction(
                        state,
                        parts,
                    )

                elif parts[0] == "PAYMENT":

                    execute_payment(
                        state,
                        parts,
                    )

                elif parts[0] == "TOP_UP":

                    execute_top_up(
                        state,
                        parts,
                    )

                elif parts[0] == "PART_RELEASE":

                    execute_part_release(
                        state,
                        parts,
                    )

                elif parts[0] == "AUCTION":

                    execute_auction(
                        state,
                        parts,
                    )

                elif parts[0] == "ADD_GOLD":

                    execute_add_gold(
                        state,
                        parts,
                    )

                elif parts[0] == "RENEW":

                    execute_renew(
                        state,
                        parts,
                    )

                elif parts[0] == "PRINT_STATEMENT":

                    loan_id = parts[1]
                    statement_day = as_date(parts[2])

                    if loan_id not in state["loans"]:
                        raise ValueError("Loan not found")

                    loan = state["loans"][loan_id]

                    if loan["status"] in ("CLOSED", "AUCTIONED"):
                        statement_principal = Decimal("0.00")
                        statement_interest = Decimal("0.00")
                        statement_penal = Decimal("0.00")
                        statement_charges = Decimal("0.00")
                        statement_status = loan["status"]
                        margin_call_date_str = ""
                        next_action_date_str = ""
                    else:
                        statement_principal = loan["principal"]
                        statement_charges = loan["charges"]
                        statement_status = loan["status"]

                        if loan["scheme"] in ("BULLET_6M", "BULLET_12M") and statement_day > loan["maturity_date"]:
                            int_to_mat = calculate_simple_interest(
                                loan["principal"], loan["rate_pct"],
                                loan["interest_paid_upto"], loan["maturity_date"]
                            )
                            int_post_mat = calculate_simple_interest(
                                loan["principal"], loan["rate_pct"],
                                loan["maturity_date"], statement_day
                            )
                            statement_penal = calculate_late_penalty(
                                int_to_mat, loan["maturity_date"], statement_day
                            )
                            statement_interest = money(int_to_mat + int_post_mat)
                        elif loan["scheme"] == "MONTHLY_12M":
                            statement_interest = calculate_interest_balance(loan, statement_day)
                            sanction_day = loan["sanction_date"].day
                            penalty = Decimal("0.00")
                            curr = loan["interest_paid_upto"]
                            y, m = curr.year, curr.month
                            while True:
                                m += 1
                                if m > 12:
                                    m = 1
                                    y += 1
                                last_d = calendar.monthrange(y, m)[1]
                                due_d = date(y, m, min(sanction_day, last_d))
                                if due_d >= statement_day:
                                    break
                                cycle_interest = calculate_simple_interest(loan["principal"], loan["rate_pct"], curr, due_d)
                                penalty += calculate_late_penalty(cycle_interest, due_d, statement_day)
                                curr = due_d
                            statement_penal = money(loan.get("penalty", Decimal("0.00")) + penalty)
                        else:
                            statement_interest = calculate_interest_balance(loan, statement_day)
                            statement_penal = loan.get("penalty", Decimal("0.00"))

                        margin_state = loan.get("margin_state", {})
                        if margin_state.get("margin_call_active") and margin_state.get("margin_call_date"):
                            margin_call_date_str = margin_state["margin_call_date"].isoformat()
                        else:
                            margin_call_date_str = ""

                        if margin_state.get("margin_call_active") and margin_state.get("cure_deadline"):
                            next_action_date_str = margin_state["cure_deadline"].isoformat()
                        elif loan["status"] == "OVERDUE" or (loan.get("maturity_date") and statement_day > loan["maturity_date"]):
                            m_date = loan["maturity_date"]
                            milestones = [
                                m_date + timedelta(days=7),
                                m_date + timedelta(days=30),
                                m_date + timedelta(days=60),
                                m_date + timedelta(days=75),
                                m_date + timedelta(days=90),
                            ]
                            upcoming = [ms for ms in milestones if ms >= statement_day]
                            if upcoming:
                                next_action_date_str = upcoming[0].isoformat()
                            else:
                                next_action_date_str = (m_date + timedelta(days=90)).isoformat()
                        elif loan["scheme"] == "MONTHLY_12M":
                            sanction_day = loan["sanction_date"].day
                            y = statement_day.year
                            m = statement_day.month
                            last_d = calendar.monthrange(y, m)[1]
                            this_month_due = date(y, m, min(sanction_day, last_d))
                            if this_month_due >= statement_day:
                                next_action_date_str = this_month_due.isoformat()
                            else:
                                m += 1
                                if m > 12:
                                    m = 1
                                    y += 1
                                last_d = calendar.monthrange(y, m)[1]
                                next_month_due = date(y, m, min(sanction_day, last_d))
                                next_action_date_str = next_month_due.isoformat()
                        else:
                            next_action_date_str = loan["maturity_date"].isoformat() if loan.get("maturity_date") else ""

                    state["statements"].append({
                        "loan_id": loan_id,
                        "as_of_date": statement_day.isoformat(),
                        "principal": money(statement_principal),
                        "accrued_interest": money(statement_interest),
                        "penal_interest": money(statement_penal),
                        "charges_due": money(statement_charges),
                        "status": statement_status,
                        "margin_call_date": margin_call_date_str,
                        "next_action_date": next_action_date_str,
                    })

                elif parts[0] == "PRINT_PLEDGE_CARD":

                    loan_id = parts[1]

                    if loan_id not in state["loans"]:
                        raise ValueError("Loan not found")

                    loan = state["loans"][loan_id]
                    if "pledge_card" in loan:
                        state["pledge_cards"].append(loan["pledge_card"])
                    else:
                        state["pledge_cards"].append({
                            "loan_id": loan_id,
                        })

                elif parts[0] == "PRINT_AUCTION_NOTICE":

                    loan_id = parts[1]

                    if loan_id not in state["loans"]:
                        raise ValueError("Loan not found")

                    state["auction_notices"].append({
                        "loan_id": loan_id,
                    })

                else:

                    raise ValueError(
                        f"Unknown command: {parts[0]}"
                    )

                record_event(
                    state,
                    command,
                    True,
                    "Processed",
                )

            except Exception as error:

                record_event(
                    state,
                    command,
                    False,
                    error,
                )

            command_index += 1

        # Run daily accrual and LTV monitoring
        # after processing commands for the date.

        run_daily_job(
            state,
            current,
        )

        current += timedelta(days=1)

    return state
