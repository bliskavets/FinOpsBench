import argparse
from datetime import datetime

# Import the high-level tools created in step 3
from tools import (
    get_repurchases_between,
    compute_cash_used,
    sum_amounts,
    dollars_to_millions,
)


def main(output_path: str):
    """Derive the total cash (in millions) spent on stock repurchases in Nov-2005."""

    # 1. Retrieve all repurchase lots that happened entirely in November 2005.
    nov_start = "2005-11-01"
    nov_end = "2005-11-30"
    repurchase_rows = get_repurchases_between(nov_start, nov_end)

    # 2. Compute the cash consideration for each lot (shares × avg. price).
    cash_per_row = [
        compute_cash_used(row["shares_purchased"], row["average_price_per_share"])
        for row in repurchase_rows
    ]

    # 3. Aggregate the cash amounts across all November lots.
    total_cash_dollars = sum_amounts(cash_per_row)

    # 4. Convert the figure into millions and round to one decimal place.
    total_cash_millions = dollars_to_millions(total_cash_dollars, ndigits=1)

    # 5. Persist the answer.
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(total_cash_millions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute Nov-2005 repurchase cash (in millions).")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
