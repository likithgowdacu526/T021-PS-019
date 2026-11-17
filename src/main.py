
from src.data_loader import load_datasets
from src.validation import validate_datasets
from src.command_processor import process_commands
from src.report_generator import generate_reports


def main():
    print("==========================================")
    print("             GOLD LOAN ENGINE")
    print("==========================================")

    print("\n[1/4] Loading datasets...")
    datasets = load_datasets()
    print("Datasets loaded successfully!")

    print("\n[2/4] Validating datasets...")
    is_valid = validate_datasets(datasets)

    if not is_valid:
        print("\nDataset validation failed.")
        print("Please correct the dataset errors.")
        return

    print("Dataset validation successful!")

    print("\n[3/4] Running Gold Loan Engine...")
    state = process_commands(datasets)

    successful = sum(event["success"] for event in state["events"])
    failed = sum(not event["success"] for event in state["events"])

    print("\nSimulation completed!")
    print("Total loans:", len(state["loans"]))
    print("Daily LTV records:", len(state["daily_ltv"]))
    print("Total events:", len(state["events"]))
    print("Successful commands:", successful)
    print("Failed commands:", failed)

    print("\n[4/4] Generating reports...")
    generate_reports(state)

    print("\n==========================================")
    print("       PROJECT EXECUTION COMPLETED")
    print("==========================================")


if __name__ == "__main__":
    main()
