import argparse
from pathlib import Path

# Import the abstractions (the tools) that sit on top of the synthetic DB.
from tools import (
    get_share_based_compensation,
    get_income_tax_benefit,
    calculate_effective_tax_rate,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2016 effective tax-rate applied to share-based compensation expense by using the provided tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: retrieve the raw figures for 2016 via the dedicated tools
    # ------------------------------------------------------------------
    expense_2016 = get_share_based_compensation(2016)
    tax_benefit_2016 = get_income_tax_benefit(2016)

    # ------------------------------------------------------------------
    # Step 2: transform the raw figures into the metric we actually need
    # ------------------------------------------------------------------
    rate_2016 = calculate_effective_tax_rate(expense_2016, tax_benefit_2016)

    # ------------------------------------------------------------------
    # Step 3: format the answer exactly as expected (one decimal + "%")
    # ------------------------------------------------------------------
    answer = f"{rate_2016}%"

    # Persist the answer so that the evaluation harness can pick it up
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()