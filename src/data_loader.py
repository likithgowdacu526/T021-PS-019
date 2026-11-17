
import pandas as pd
from pathlib import Path

# Find the project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Dataset folder
DATA_DIR = BASE_DIR / "data"


def load_datasets():

    customers = pd.read_csv(DATA_DIR / "customers.csv")

    gold_prices = pd.read_csv(DATA_DIR / "gold_prices.csv")

    holidays = pd.read_csv(DATA_DIR / "holidays.csv")

    packets = pd.read_csv(DATA_DIR / "packets.csv")

    items = pd.read_csv(DATA_DIR / "items.csv")

    opening_loans = pd.read_csv(DATA_DIR / "opening_loans.csv")

    datasets = {
        "Customers": customers,
        "Gold Prices": gold_prices,
        "Holidays": holidays,
        "Packets": packets,
        "Items": items,
        "Opening Loans": opening_loans
    }

    return datasets


def display_datasets():

    datasets = load_datasets()

    print("\n========== DATASET LOADING ==========\n")

    for name, df in datasets.items():

        print(f"\n{name}")

        print("Rows:", len(df))

        print("Columns:", list(df.columns))

        print(df.head(3))

        print("-----------------------------------")


if __name__ == "__main__":
    display_datasets()
