import argparse
from tools_augmented import (
    get_grand_total_maturities,
    list_years_after,
    get_amount_for_year,
    get_amount_for_bucket,
    add_values,
    calculate_percentage,
)

"""
correct_plan_augmented.py
=========================
Deterministic script that derives the answer to the question
    "What percentage of total maturities of debt come due after 2019?"
using ONLY the high-level helper functions exposed in `tools_augmented.py`.

Logical steps
-------------
1. Fetch the grand-total of all scheduled maturities (denominator).
2. Build the numerator:
   a. Gather the list of calendar years strictly after 2019.
   b. For each of those years, obtain its individual maturity amount.
   c. Add the special open-ended bucket labelled "thereafter".
   d. Sum everything to obtain the total portion maturing after 2019.
3. Convert the fraction (numerator / denominator) to a whole-number
   percentage string.
4. Persist the answer to the path provided by `--output`.

No hidden constants representing the answer are embedded – everything is
pulled from the database via the sanctioned tool interface.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Compute % of debt maturities coming due after 2019 via augmented tools"
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1: denominator
    grand_total = get_grand_total_maturities()
    if grand_total is None:
        raise RuntimeError("Grand-total maturities missing; database corrupt?")

    # Step 2a: identify all explicit calendar years > 2019
    future_years = list_years_after(2019)

    # Step 2b: retrieve each year's amount
    year_amounts = []
    for yr in future_years:
        amt = get_amount_for_year(yr)
        if amt is None:
            # Defensive programming – shouldn’t happen, but skip if it does.
            continue
        year_amounts.append(amt)

    # Step 2c: include the open-ended "thereafter" bucket
    thereafter_amt = get_amount_for_bucket("thereafter")
    if thereafter_amt is not None:
        year_amounts.append(thereafter_amt)

    # Step 2d: sum everything
    numerator = add_values(year_amounts)

    # Step 3: percentage calculation
    answer = calculate_percentage(numerator, grand_total)

    # Step 4: write to disk
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
