import argparse
import os
from tools_augmented import (
    list_available_years_for_category,
    get_quarterly_expenses,
    sum_amounts,
    compute_percentage_increase,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in contingent rent expense from 2010 to 2011 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1. Verify that both target years are present in the database for the desired category.
    years = list_available_years_for_category("contingent_rent")
    if 2010 not in years or 2011 not in years:
        raise ValueError("Required fiscal years (2010, 2011) not found for contingent_rent category.")

    # 2. Fetch quarterly figures and compute annual totals for each year
    q_2010 = get_quarterly_expenses("contingent_rent", 2010)  # returns list of (period, amount)
    q_2011 = get_quarterly_expenses("contingent_rent", 2011)

    amt_2010 = sum_amounts([amt for _, amt in q_2010])
    amt_2011 = sum_amounts([amt for _, amt in q_2011])

    # 3. Calculate percentage increase between the two totals
    percent_change = compute_percentage_increase(amt_2010, amt_2011)

    # 4. Persist result
    if os.path.dirname(args.output):
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percent_change)


if __name__ == "__main__":
    main()
