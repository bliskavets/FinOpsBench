import argparse

from tools_augmented import (
    get_earnings_amount,
    get_total_stock_comp,
    compare_amounts_is_first_greater,
)


###############################################################################
# correct_plan_augmented.py                                                   #
# --------------------------------------------------------------------------- #
# This script reproduces the reasoning steps an LLM agent is expected to take #
# in the *augmented* synthetic environment in order to answer the question:   #
#                                                                             #
#   "Was interest income greater than stock-based compensation cost in 2010   #
#    for PPG Industries?"                                                     #
#                                                                             #
# The code purposefully goes through several tool calls – mirroring the       #
# multi-hop pathway an agent should discover – and finally writes the answer  #
# ("yes" / "no") into the file provided via --output.                         #
###############################################################################

COMPANY_NAME = "PPG Industries"
YEAR = 2010
INTEREST_CATEGORY = "interest income"


def main():
    parser = argparse.ArgumentParser(
        description="Determine if interest income exceeded stock-based compensation cost in 2010 for PPG Industries."
    )
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Obtain the 2010 interest income amount for PPG Industries.
    # ------------------------------------------------------------------
    interest_income_2010 = get_earnings_amount(COMPANY_NAME, YEAR, INTEREST_CATEGORY)

    # ------------------------------------------------------------------
    # 2. Obtain the total stock-based compensation cost for 2010.
    # ------------------------------------------------------------------
    stock_comp_cost_2010 = get_total_stock_comp(COMPANY_NAME, YEAR)

    # ------------------------------------------------------------------
    # 3. Compare the two amounts using the provided comparison helper.
    # ------------------------------------------------------------------
    interest_is_greater = compare_amounts_is_first_greater(
        interest_income_2010, stock_comp_cost_2010
    )

    # ------------------------------------------------------------------
    # 4. Formulate the final yes/no answer.
    # ------------------------------------------------------------------
    answer = "yes" if interest_is_greater else "no"

    # ------------------------------------------------------------------
    # 5. Persist the answer.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
