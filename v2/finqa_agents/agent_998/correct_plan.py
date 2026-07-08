import argparse

# Import the high-level tools that abstract away raw SQL access.
from tools import (
    get_future_receipt_amount,
    get_total_future_receipts,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of total future minimum rental "
        "receipts that are due in 2004 (as of 31-Dec-2002)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Step 1 – fetch the 2004 rental-receipt amount (in thousands of USD).
    receipts_2004 = get_future_receipt_amount("2004")

    # Step 2 – fetch the grand total of all future rental receipts.
    total_receipts = get_total_future_receipts()

    # Step 3 – express the 2004 amount as a percentage of the total.
    answer = calculate_percentage(receipts_2004, total_receipts)

    # Persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
