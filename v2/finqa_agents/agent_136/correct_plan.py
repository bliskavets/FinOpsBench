import argparse

from tools import (
    get_adjustment_amount,
    absolute_value,
    calculate_percentage,
)


def compute_tax_rate_on_gross_adjustment() -> str:
    """Derive the tax rate that applies to the gross cumulative-effect adjustment.

    Steps (and related tools):
    1. Pull the gross adjustment amount               – get_adjustment_amount("gross")
    2. Pull the tax adjustment amount                 – get_adjustment_amount("tax")
    3. Convert the (negative) tax amount to positive  – absolute_value()
    4. Express tax as a percentage of gross           – calculate_percentage()
    """
    gross_amount = get_adjustment_amount("gross")
    tax_amount   = get_adjustment_amount("tax")

    positive_tax = absolute_value(tax_amount)

    return calculate_percentage(positive_tax, gross_amount, rounding=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where answer will be written")
    args = parser.parse_args()

    answer = compute_tax_rate_on_gross_adjustment()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
