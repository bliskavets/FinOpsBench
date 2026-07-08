"""correct_plan_augmented.py
-------------------------------------------------
Reference solution that leverages ONLY the public
APIs exposed in tools_augmented.py to arrive at the
answer to the question:

    "What is the increase observed in the interest
     net of capitalized interest during 2015 and 2016?"

Key observations about the augmented DB/tools
---------------------------------------------
1. The metric of interest ("interest net of capitalized interest") is not
   stored directly. We must compute it per-year as:

       net_interest(year) = interest_expense(year) - capitalized_interest(year)

2. Once the per-year net values are known for 2015 (old) and 2016 (new) we can
   feed them into the generic `calculate_percentage_change` helper that
   returns a nicely formatted percentage string (one decimal place).

3. All data manipulation is performed through the abstractions in
   tools_augmented.py — no raw SQL or DB access is used here.
"""
from __future__ import annotations

import argparse

from tools_augmented import (
    get_metric_value,
    calculate_difference,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Constants used throughout the solution
# ---------------------------------------------------------------------------
INTEREST_EXPENSE_METRIC = "interest expense"
CAPITALIZED_INTEREST_METRIC = "capitalized interest"
YEAR_OLD = 2015  # baseline year
YEAR_NEW = 2016  # comparison year


def compute_net_interest(year: int) -> int:
    """Return *interest expense – capitalized interest* for a given *year*."""
    interest_expense = get_metric_value(INTEREST_EXPENSE_METRIC, year)
    cap_interest = get_metric_value(CAPITALIZED_INTEREST_METRIC, year)
    return int(calculate_difference(interest_expense, cap_interest))


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Compute the 2015→2016 percentage increase of net interest (augmented path)."
    )
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    # Step-1: Derive net interest amounts for each year via two DB fetches + subtraction
    net_2015 = compute_net_interest(YEAR_OLD)
    net_2016 = compute_net_interest(YEAR_NEW)

    # Step-2: Calculate percentage change (formatted string, e.g. '13.5%')
    answer = calculate_percentage_change(net_2015, net_2016)

    # Step-3: Persist result
    with open(args.output, "w", encoding="utf-8") as fout:
        fout.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()