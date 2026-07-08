import argparse
from tools import (
    list_all_long_term_debt_years,
    get_long_term_debt_maturity_amount,
)

# -----------------------------------------------------------------------------
# correct_plan.py – Deterministic reference solution for the current question
# -----------------------------------------------------------------------------
# QUESTION (re-stated for clarity):
#   "Is the long-term debt maturing in 2021 greater than 2022?"
#
# The script uses the public helper tools exposed in tools.py to retrieve the
# scheduled long-term debt maturities for 2021 and 2022 and then compares them.
# The final answer is written to the file specified by the --output argument as
# a lowercase string ("yes" or "no").
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discovery: confirm the years we are interested in exist in
    # the data set.  (While not strictly required, this demonstrates the
    # agent-like behaviour of inspecting the available years first.)
    # ------------------------------------------------------------------
    available_years = list_all_long_term_debt_years()
    if 2021 not in available_years or 2022 not in available_years:
        raise ValueError("Required maturity years (2021 & 2022) are missing from the database.")

    # ------------------------------------------------------------------
    # Step 2 – fetch the individual maturity amounts for the target years.
    # ------------------------------------------------------------------
    amt_2021 = get_long_term_debt_maturity_amount(2021)
    amt_2022 = get_long_term_debt_maturity_amount(2022)

    # ------------------------------------------------------------------
    # Step 3 – compare and decide.
    # ------------------------------------------------------------------
    answer = "yes" if amt_2021 > amt_2022 else "no"

    # ------------------------------------------------------------------
    # Step 4 – persist result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()