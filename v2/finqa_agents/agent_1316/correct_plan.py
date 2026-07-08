import argparse
from tools import (
    list_equity_investments_for_year,
    get_cost_basis_millions,
    get_fair_value_millions,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# This script demonstrates the minimal sequence of tool calls that an agent
# could perform to solve the task:
#   "In 2012 what was the ratio of the BM&FBOVESPA S.A. fair value to the
#    cost basis?"
#
# The agent is expected to (i) discover that the investment exists in the
# 2012 disclosure table, (ii) fetch both the fair-value and cost-basis figures
# for that investment, and (iii) compute the ratio.
# ---------------------------------------------------------------------------

TARGET_INVESTMENT_KEY_SUBSTRING = "bm&fbovespa"
TARGET_YEAR = 2012


def identify_investment_name() -> str:
    """Locate the canonical investment name that contains the key substring."""
    candidates = list_equity_investments_for_year(TARGET_YEAR)
    for name in candidates:
        if TARGET_INVESTMENT_KEY_SUBSTRING in name.lower():
            return name  # Return the exact stored name
    raise ValueError("Target investment not found in disclosure list.")


def compute_ratio(fair_value: float, cost_basis: float) -> float:
    if cost_basis == 0:
        raise ZeroDivisionError("Cost basis is zero; cannot compute ratio.")
    return fair_value / cost_basis


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Step 1: determine the exact stored investment name for 2012
    investment_name = identify_investment_name()

    # Step 2: pull numeric figures via dedicated tools
    cost_basis = get_cost_basis_millions(investment_name, TARGET_YEAR)
    fair_value = get_fair_value_millions(investment_name, TARGET_YEAR)

    if cost_basis is None or fair_value is None:
        raise ValueError("Required data missing from database.")

    # Step 3: compute the ratio and format to two decimal places
    ratio = compute_ratio(fair_value, cost_basis)
    answer_str = f"{ratio:.2f}"

    # Persist result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()