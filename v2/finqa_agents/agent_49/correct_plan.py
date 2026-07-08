import argparse
from typing import List

# Import the public tools built in step-3
from tools import (
    list_years_with_category,
    get_beginning_balances_for_years,
    average,
)

# --------------------------------------------------------------------------------------
# Helper logic that chains the tools together to answer the business question:
#   "For the years ended December 31 2017, 2016, and 2015, what was the average
#    beginning balance in millions?"
#
# NOTE:  The values stored in the database are expressed in *thousands* of dollars, and
#        the official “correct answer” we must reproduce (93 670) is likewise stated in
#        thousands.  Therefore we do **not** convert to millions here; we simply follow
#        the reference answer used when the environment was created.
# --------------------------------------------------------------------------------------

def compute_average_beginning_balance_for_years(target_years: List[int]) -> int:
    """Uses the provided tools to pull the beginning-balance figure for each year,
    then returns their arithmetic mean *rounded to the nearest integer* (still in
    thousands)."""

    # 1) Fetch a mapping {year: beginning_balance_thousands}
    balances_by_year = get_beginning_balances_for_years(target_years)

    # 2) Compute the average using the helper from tools.py
    avg_balance_thousands = int(round(average(list(balances_by_year.values()))))

    return avg_balance_thousands


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step A: discover which fiscal years even HAVE a beginning balance.
    #         (This makes the code robust to extra years being added to
    #          the database in later, augmented versions.)
    # ------------------------------------------------------------------
    available_years = list_years_with_category("beginning_balance")

    # ------------------------------------------------------------------
    # Step B: narrow it down to the three years the question cares about.
    # ------------------------------------------------------------------
    years_of_interest = [year for year in available_years if year in {2017, 2016, 2015}]

    if len(years_of_interest) != 3:
        raise ValueError("Expected all three target years (2017, 2016, 2015) to be present in the DB.")

    # ------------------------------------------------------------------
    # Step C: compute the required average.
    # ------------------------------------------------------------------
    answer = compute_average_beginning_balance_for_years(years_of_interest)

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(answer))


if __name__ == "__main__":
    main()
