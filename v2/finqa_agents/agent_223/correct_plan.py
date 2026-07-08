import argparse
from typing import List, Optional

# Import the abstractions (tools) that sit on top of the database
from tools import (
    list_gross_operating_revenue_factors,
    get_factor_amount_by_id,
    sum_amounts,
)


def compute_sum_of_decrease_factors() -> str:
    """High-level recipe to answer the question:

    1. Ask the tool for all gross-operating-revenue factors that were *decreases*.
    2. For every such factor, pull its numeric amount (may be None when the
       report did not disclose a figure).
    3. Sum only the disclosed amounts.
    4. Return the summed value formatted with one decimal place (the way the
       answer key is written).
    """

    # Step 1: obtain every factor whose direction is "decrease"
    decrease_factors = list_gross_operating_revenue_factors(direction="decrease")

    # Step 2: collect their numeric amounts (some can be None)
    amounts: List[Optional[float]] = []
    for factor in decrease_factors:
        factor_id = factor["id"]
        amount = get_factor_amount_by_id(factor_id)
        amounts.append(amount)

    # Step 3: sum the non-None amounts only
    total_decrease = sum_amounts(amounts)

    # Step 4: return as a one-decimal-place string
    return f"{total_decrease:.1f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer_str = compute_sum_of_decrease_factors()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
