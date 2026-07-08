import argparse

from tools import (
    get_impact_amount_for_year,
    get_unrecognized_tax_benefits_balance,
)

def compute_percentage(year: int) -> str:
    """Compute the percentage of unrecognized tax benefits that would impact
    the effective tax rate if recognised for the given year.
    Returns the value formatted as a percentage string (e.g., "85%" or "85.00%").
    """
    impact_mln = get_impact_amount_for_year(year)
    balance_mln = get_unrecognized_tax_benefits_balance(year)

    if balance_mln == 0:
        raise ZeroDivisionError("Balance of unrecognized tax benefits is zero; cannot compute percentage.")

    percent = (impact_mln / balance_mln) * 100.0

    # If the percentage is an integer value, drop the decimal part for cleaner output.
    if percent.is_integer():
        return f"{int(percent)}%"
    else:
        return f"{percent:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the desired percentage and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_percentage(2010)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
