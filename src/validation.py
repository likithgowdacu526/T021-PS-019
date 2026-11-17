
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def validate_datasets(datasets):

    print("\n========== DATA VALIDATION ==========\n")

    required_columns = {
        "Customers": [
            "customer_id", "customer_name", "mobile", "city", "kyc_ref"
        ],
        "Gold Prices": [
            "price_date", "price_22k_per_gram"
        ],
        "Holidays": [
            "holiday_date", "description"
        ],
        "Packets": [
            "packet_id", "customer_id", "received_date", "branch"
        ],
        "Items": [
            "item_id", "packet_id", "description",
            "gross_weight_g", "stone_weight_g",
            "purity_karat", "pledged_on"
        ],
        "Opening Loans": [
            "loan_id", "packet_id", "customer_id", "scheme",
            "sanction_date", "principal", "rate_pct",
            "avg_price_at_sanction", "valuation_at_sanction",
            "interest_paid_upto", "maturity_date", "status"
        ]
    }

    errors = []

    for name, df in datasets.items():

        print(f"Checking {name}...")

        # Check required columns
        for column in required_columns[name]:

            if column not in df.columns:
                errors.append(
                    f"{name}: Missing column {column}"
                )

        # Check empty datasets
        if df.empty:
            errors.append(f"{name}: Dataset is empty")

        # Check duplicate IDs
        id_columns = {
            "Customers": "customer_id",
            "Gold Prices": "price_date",
            "Holidays": "holiday_date",
            "Packets": "packet_id",
            "Items": "item_id",
            "Opening Loans": "loan_id"
        }

        id_column = id_columns[name]

        if id_column in df.columns:
            if df[id_column].duplicated().any():
                errors.append(
                    f"{name}: Duplicate values in {id_column}"
                )

    # Check item weights
    items = datasets["Items"]

    if "gross_weight_g" in items.columns and "stone_weight_g" in items.columns:

        invalid_weights = items[
            (items["gross_weight_g"] <= 0) |
            (items["stone_weight_g"] < 0) |
            (items["stone_weight_g"] >= items["gross_weight_g"])
        ]

        if not invalid_weights.empty:
            errors.append("Items: Invalid gold weights found")

    # Check accepted purity values
    if "purity_karat" in items.columns:

        invalid_purity = items[
            ~items["purity_karat"].isin([14, 18, 20, 22])
        ]

        if not invalid_purity.empty:
            errors.append("Items: Invalid purity values found")

    if errors:

        print("\nVALIDATION FAILED")

        for error in errors:
            print("-", error)

        return False

    print("\nAll datasets passed basic validation!")

    return True
