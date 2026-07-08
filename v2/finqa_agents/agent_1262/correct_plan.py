import argparse
from tools import (
    get_regulatory_liability_amount,
    get_total_regulatory_liabilities,
)


def compute_percentage(year: int = 2017) -> str:
    """Compute the percentage share of income-tax related liabilities.

    Steps (mirrors how a reasoning agent would operate):
    1. Obtain the dollar amount for the category *"income taxes recovered through rates"* for the
       requested year using the dedicated tool.
    2. Obtain the *total regulatory liabilities* amount for the same year via its own tool.
    3. Calculate (category / total) * 100 and round to the nearest whole percent, following the
       rounding convention used in the source document.
    """

    income_taxes = get_regulatory_liability_amount(
        year, "income taxes recovered through rates"
    )
    if income_taxes is None:
        raise ValueError(
            f"Could not locate income tax liability amount for year {year} in the database."
        )

    total_liabilities = get_total_regulatory_liabilities(year)
    if total_liabilities is None:
        raise ValueError(f"Total regulatory liabilities for year {year} not found in database.")

    # Calculate percentage and round to whole number (e.g., 75%)
    percentage = round((income_taxes / total_liabilities) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of income taxes within total regulatory liabilities."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be stored."
    )
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()