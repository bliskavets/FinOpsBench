import argparse
from pathlib import Path
from typing import List, Tuple

# Import the augmented tool-layer helpers
from tools_augmented import (
    list_purchase_periods,
    add,
    percent_change,
)


def _annual_total(year: int) -> float:
    """Helper that converts the two semi-annual rows for *year* into an annual sum."""
    # Step 1 ─ fetch the granular period data    
    periods: List[Tuple[int, float]] = list_purchase_periods(year)  # [(period_id, shares)]

    # Extract only the *shares_million* column
    shares_values = [shares for _pid, shares in periods]

    # Step 2 ─ aggregate the two numbers into a yearly total
    return add(shares_values)


def main() -> str:
    """Compute the percentage change in employee-purchased shares from 2008 → 2009."""
    # Obtain annual totals for both years (in millions of shares)
    total_2009 = _annual_total(2009)
    total_2008 = _annual_total(2008)

    # Step 3 ─ transform the two totals into the requested percent change string
    return percent_change(total_2009, total_2008)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    answer = main()

    # Persist answer for evaluation purposes
    Path(args.output).write_text(answer)
