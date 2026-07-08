import argparse
import os

from tools import (
    get_stock_based_compensation,
    get_income_tax_benefit,
    compute_rate,
)

def derive_income_tax_rate(year: int = 2015) -> str:
    """Derive the income-tax benefit rate for stock compensation for a given year.

    The rate is defined as |income tax benefit| divided by the gross
    stock-based compensation expense.  The disclosure presents the benefit as
    a negative number (since it reduces expense), so we take its absolute
    value before dividing.

    The final answer is formatted with one decimal place followed by the % sign
    to match typical reporting conventions (e.g., "36.4%").
    """
    gross_comp = get_stock_based_compensation(year)
    tax_benefit = get_income_tax_benefit(year)

    # The benefit is recorded as a negative number in the database; convert
    # to a positive magnitude for the rate calculation.
    rate_pct = compute_rate(abs(tax_benefit), gross_comp, as_percentage=True)

    # One decimal place, then add the percent symbol.
    return f"{rate_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the income-tax benefit rate for stock compensation.")
    parser.add_argument("--output", required=True, help="Path to write the answer as plain text")
    args = parser.parse_args()

    answer = derive_income_tax_rate()

    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()