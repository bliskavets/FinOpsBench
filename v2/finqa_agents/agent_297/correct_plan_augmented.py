import argparse

from tools_augmented import (
    get_top_n_debt_for_company_category,
    calculate_percent_higher,
    format_percent,
)


"""correct_plan_augmented.py
--------------------------------
This script implements the *reference* solution for the augmented synthetic
finance environment.

Goal:  Answer the question
    "2012 debt maturities is what percent higher than the next highest year (2011)?"

Database complexity (multiple companies / categories) is hidden behind helper
functions in `tools_augmented`.  The canonical solution path is:

1. Fetch the two largest yearly debt-maturity figures for the company
   "Entergy" in the category "Long-term Maturity".
2. Calculate the percentage by which the bigger value (2012) exceeds the next
   highest (2011).
3. Format the numeric result into a string such as "304%" and persist it.

The code purposefully refrains from hard-coding the answer; instead it derives
it from database contents via the abstraction tools.
"""

COMPANY_NAME = "Entergy"
CATEGORY_NAME = "Long-term Maturity"
TOP_N = 2  # we only need the two highest values


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent difference between 2012 debt maturities and the next highest year for Entergy.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the two highest debt amounts for the specified filters.
    # ------------------------------------------------------------------
    top_two = get_top_n_debt_for_company_category(COMPANY_NAME, CATEGORY_NAME, n=TOP_N)
    if len(top_two) < 2:
        raise RuntimeError("Insufficient data: expected at least two yearly figures for Entergy long-term maturities.")

    # The helper returns tuples (year, amount) ordered from largest amount down.
    (year_big, amt_big), (year_small, amt_small) = top_two

    # ------------------------------------------------------------------
    # 2. Compute the percentage difference.
    # ------------------------------------------------------------------
    pct = calculate_percent_higher(amt_big, amt_small, round_result=True)

    # ------------------------------------------------------------------
    # 3. Produce human-readable formatted answer.
    # ------------------------------------------------------------------
    answer_str = format_percent(pct)

    # ------------------------------------------------------------------
    # 4. Persist the result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
