import argparse
from typing import List

# Import augmented tool layer (STEP-6)
from tools_augmented import (
    list_payment_level_years,
    get_quarterly_principal_amount,
)

###############################################################################
# correct_plan_augmented.py  (STEP-7)
# ---------------------------------------------------------------------------
# Reference implementation that navigates the *augmented* tool-API to arrive
# at the verified answer for the task:
#     "What is the total amount of principle payment paid from 2008 to 2011?"
#
# Domain reasoning encoded below (no LLM involved):
#   1. Decide which loan in the database the narrative refers to.  From the
#      scenario text we know the relevant facility is the "UK Acquisition Term
#      Loan" (hard-coded constant because the agent will have to discover the
#      same fact from the prompt at run-time).
#   2. Ask for all *effective years* between 2008 and 2011 inclusive during
#      which a new quarterly principal level starts.  (Tool:
#      list_payment_level_years)
#   3. For every such milestone year, retrieve the corresponding quarterly
#      amount.  (Tool: get_quarterly_principal_amount)
#   4. Aggregate the distinct amounts and format the result as a monetary
#      string.
###############################################################################

LOAN_NAME = "UK Acquisition Term Loan"
START_YEAR = 2008
END_YEAR = 2011


def compute_total_principal(loan_name: str, start_year: int, end_year: int) -> int:
    """Return the sum (in USD millions) of the quarterly principal amounts that
    first *start* within the year interval [start_year, end_year].
    """
    # 1. Discover which years introduce new payment levels for this loan
    milestone_years: List[int] = list_payment_level_years(loan_name, start_year, end_year)

    # 2. Gather the corresponding payment amounts
    amounts: List[int] = []
    for yr in milestone_years:
        amt = get_quarterly_principal_amount(loan_name, yr)
        if amt is not None:
            amounts.append(amt)

    # 3. Aggregate
    return sum(amounts)


def main():
    parser = argparse.ArgumentParser(description="Compute total principal payments 2008-2011 using augmented tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    total_millions = compute_total_principal(LOAN_NAME, START_YEAR, END_YEAR)

    answer = f"$ {total_millions} million"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()