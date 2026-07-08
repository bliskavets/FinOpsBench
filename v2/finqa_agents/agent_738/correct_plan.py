import argparse
from tools import (
    get_total_contractual_obligations,
    get_contractual_obligation_category_total,
)


def calculate_percentage(part: float, whole: float) -> str:
    """Return the percentage (rounded to nearest whole number) as a string with a % sign."""
    if whole == 0:
        raise ValueError("Whole cannot be zero when calculating percentage.")
    pct = round((part / whole) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    fiscal_year = 2007

    # 1. Retrieve the overall total contractual obligations for FY 2007
    total_obligations = get_total_contractual_obligations(fiscal_year)

    # 2. Retrieve the long-term debt component for FY 2007
    long_term_debt_total = get_contractual_obligation_category_total(
        fiscal_year, "long-term debt"
    )

    # 3. Compute the percentage
    answer = calculate_percentage(long_term_debt_total, total_obligations)

    # 4. Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
