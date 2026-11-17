
from pathlib import Path
from decimal import Decimal
import json
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"


def clean_value(value):
    """Convert values into CSV-friendly formats."""
    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, (set, list, tuple)):
        return ";".join(str(v) for v in value)

    if isinstance(value, dict):
        return json.dumps(value, default=str)

    if pd.isna(value) or value is None:
        return ""

    return str(value) if not isinstance(value, (int, float, bool)) else value


def dataframe_lookup(dataframe, key_column):
    """Create a lookup dictionary from a DataFrame."""
    if dataframe is None or dataframe.empty:
        return {}

    return {
        str(row[key_column]): row.to_dict()
        for _, row in dataframe.iterrows()
    }


def generate_pledge_cards(state):
    """
    Generate pledge card records for pledge_cards.csv.
    One row per loan.
    Columns, in order:
    loan_id, packet_id, accepted_items, net_weight_g, fine_weight_g,
    avg_price, valuation, eligible_amount, principal, ltv_pct,
    rate_pct, processing_fee, valuation_charge, gst
    """
    records = []
    if state.get("pledge_cards"):
        for card in state["pledge_cards"]:
            if "accepted_items" in card:
                records.append(card)
            else:
                loan_id = card.get("loan_id")
                loan = state["loans"].get(loan_id)
                if loan and "pledge_card" in loan:
                    records.append(loan["pledge_card"])
    else:
        for loan in state["loans"].values():
            if "pledge_card" in loan:
                records.append(loan["pledge_card"])
    return records


def generate_statements(state):
    """
    Generate statement records for statements.csv.
    One row per PRINT_STATEMENT.
    Columns, in order:
    loan_id, as_of_date, principal, accrued_interest, penal_interest,
    charges_due, status, margin_call_date, next_action_date
    """
    records = []
    for stmt in state.get("statements", []):
        records.append({
            "loan_id": stmt.get("loan_id", ""),
            "as_of_date": stmt.get("as_of_date", stmt.get("date", "")),
            "principal": stmt.get("principal", stmt.get("principal_outstanding", Decimal("0.00"))),
            "accrued_interest": stmt.get("accrued_interest", Decimal("0.00")),
            "penal_interest": stmt.get("penal_interest", stmt.get("penalty", Decimal("0.00"))),
            "charges_due": stmt.get("charges_due", stmt.get("outstanding_charges", Decimal("0.00"))),
            "status": stmt.get("status", stmt.get("loan_status", "ACTIVE")),
            "margin_call_date": stmt.get("margin_call_date", ""),
            "next_action_date": stmt.get("next_action_date", ""),
        })
    return records


def write_csv(records, filename, columns=None):
    output_path = OUTPUT_DIR / filename

    dataframe = pd.DataFrame(records)

    if columns is not None and not dataframe.empty:
        existing_cols = [c for c in columns if c in dataframe.columns]
        dataframe = dataframe[existing_cols]

    if not dataframe.empty:
        for column in dataframe.columns:
            dataframe[column] = dataframe[column].map(clean_value)

    dataframe.to_csv(output_path, index=False)

    print(f"Generated: {output_path}")
    print(f"Records: {len(dataframe)}")

    return output_path


def generate_reports(state):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\n========== REPORT GENERATION ==========\n")

    pledge_cards = generate_pledge_cards(state)
    statements = generate_statements(state)

    files = {}

    pledge_columns = [
        "loan_id", "packet_id", "accepted_items", "net_weight_g", "fine_weight_g",
        "avg_price", "valuation", "eligible_amount", "principal", "ltv_pct",
        "rate_pct", "processing_fee", "valuation_charge", "gst"
    ]
    files["pledge_cards"] = write_csv(
        pledge_cards,
        "pledge_cards.csv",
        columns=pledge_columns
    )

    daily_ltv_columns = [
        "date", "loan_id", "principal", "accrued_interest", "market_value",
        "ltv_pct", "above_75_streak", "flag"
    ]
    files["daily_ltv"] = write_csv(
        state.get("daily_ltv", []),
        "daily_ltv.csv",
        columns=daily_ltv_columns
    )

    statement_columns = [
        "loan_id", "as_of_date", "principal", "accrued_interest", "penal_interest",
        "charges_due", "status", "margin_call_date", "next_action_date"
    ]
    files["statements"] = write_csv(
        statements,
        "statements.csv",
        columns=statement_columns
    )

    auction_columns = [
        "loan_id", "auction_date", "reserve_price", "sale_proceeds", "auction_expenses",
        "interest_recovered", "charges_recovered", "principal_recovered", "surplus",
        "deficit", "status"
    ]
    files["auction_settlements"] = write_csv(
        state.get("auction_settlements", []),
        "auction_settlements.csv",
        columns=auction_columns
    )

    print("\nAll reports generated successfully.")

    return files
