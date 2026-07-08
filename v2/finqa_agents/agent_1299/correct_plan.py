import argparse
from pathlib import Path
import os

# Import the public tools created in tools.py
from tools import (
    get_total_commitment_amount,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Execute the correct plan that answers the contractual-commitments question."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer string will be written."
    )
    args = parser.parse_args()

    # Step 1 ────────────────────────────────────────────────────────────
    # Retrieve the grand-total of all contractual commitments.
    grand_total = get_total_commitment_amount("total")  # 345.0 in millions

    # Step 2 ────────────────────────────────────────────────────────────
    # Retrieve the total that corresponds specifically to "other purchase commitments".
    other_commitments_total = get_total_commitment_amount("other purchase commitments")  # 160.0 in millions

    # Step 3 ────────────────────────────────────────────────────────────
    # Convert the ratio (other / grand total) into a formatted percentage string, rounded
    # to the nearest integer (the default behaviour of calculate_percentage).
    answer = calculate_percentage(other_commitments_total, grand_total)

    # Step 4 ────────────────────────────────────────────────────────────
    # Persist the answer so that the evaluation harness can read it.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
