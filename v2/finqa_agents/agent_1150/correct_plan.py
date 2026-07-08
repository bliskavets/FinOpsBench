import argparse
import sys

# Import tools built in step 3
from tools import get_component_amount, calculate_percentage


def compute_goodwill_portion(acquisition_id: int = 1) -> str:
    """Return goodwill as a percentage of total purchase consideration."""
    # 1. Fetch raw numbers from the DB through the provided abstraction tools
    goodwill_amount = get_component_amount(acquisition_id, "goodwill")
    total_consideration = get_component_amount(acquisition_id, "total_purchase_consideration")

    # 2. Convert the values into a percentage (helper tool does formatting)
    percentage_str = calculate_percentage(goodwill_amount, total_consideration, decimals=1)
    return percentage_str


def main():
    parser = argparse.ArgumentParser(description="Compute goodwill portion using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored.")
    args = parser.parse_args()

    try:
        answer = compute_goodwill_portion()
    except Exception as exc:
        # For robustness in automated harnesses, ensure we always exit explicitly
        print(f"Error while computing answer: {exc}", file=sys.stderr)
        sys.exit(1)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
