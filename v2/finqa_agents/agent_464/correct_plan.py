import argparse
from typing import List

# Import the public tools built in STEP-3
from tools import list_effective_years, get_principal_payment_amount

###############################################################################
# correct_plan.py  (STEP-4)
# ---------------------------------------------------------------------------
# This script demonstrates the *reference* chain-of-thought that an automated
# agent is expected to reconstruct by calling the available tools.  The steps
# are purely symbolic (no language-model reasoning) and rely exclusively on
# the abstractions provided in `tools.py`.
#
# Task – restated:
#   "What is the total amount of principal payment paid from 2008 to 2011?"
#
# Logical plan:
#   1. Identify all years in the range [2008, 2011] for which a fresh quarterly
#      principal-payment level is introduced.  (Tool: list_effective_years)
#   2. For each such year, fetch the corresponding amount in USD millions.
#      (Tool: get_principal_payment_amount)
#   3. Sum those distinct amounts to obtain the aggregate.
#   4. Format the result as “$ <total> million”.
###############################################################################

START_YEAR = 2008
END_YEAR = 2011


def compute_total_principal(start_year: int, end_year: int) -> int:
    """Return the total of the first-time principal amounts that become
    effective between *start_year* and *end_year* inclusive.
    The amounts are denominated in USD millions.
    """
    # 1. Discover relevant years
    years: List[int] = list_effective_years(start_year, end_year)

    # 2. Retrieve individual amounts
    amounts = []
    for yr in years:
        amt = get_principal_payment_amount(yr)
        # Defensive programming: skip None values (should not occur here)
        if amt is not None:
            amounts.append(amt)

    # 3. Aggregate
    return sum(amounts)


def main():
    parser = argparse.ArgumentParser(description="Compute total principal payments 2008-2011")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    total_millions = compute_total_principal(START_YEAR, END_YEAR)

    final_answer = f"$ {total_millions} million"

    # Persist the answer for the autograder
    with open(args.output, "w") as fh:
        fh.write(final_answer)


if __name__ == "__main__":
    main()