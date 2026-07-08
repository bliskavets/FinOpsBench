import argparse

from tools_augmented import (
    get_restricted_stock_figure,
    get_esp_policy_value,
    compute_percentage_of_amount,
    format_million_amount,
)

# ---------------------------------------------------------------------------
# Configuration constants – adjust here if scenario or policy names change
# ---------------------------------------------------------------------------
TARGET_YEAR: int = 2008
FIGURE_TYPE: str = "expense"  # we need the compensation EXPENSE figure
POLICY_NAME: str = "max_purchase_percentage"


def derive_compensation_portion(year: int) -> str:
    """Return the formatted dollar amount that employees will devote to stock.

    Steps (minimum-two-hop path):
        1. Retrieve the *expense* figure for restricted stock in the given year
           (millions of dollars).
        2. Retrieve the ESP plan percentage limit from policy table.
        3. Apply the percentage to the figure.
        4. Format the result as "$ X.XX million" with two decimals.
    """
    # Hop 1: restricted-stock figure
    expense_million: float = get_restricted_stock_figure(year, FIGURE_TYPE)

    # Hop 2: ESP plan policy percentage
    pct: float = get_esp_policy_value(POLICY_NAME)

    # Simple arithmetic – still considered another operation along the chain
    portion_million: float = compute_percentage_of_amount(expense_million, pct)

    # Final human-readable formatting
    return format_million_amount(portion_million, precision=2)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the augmented toolset.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    answer: str = derive_compensation_portion(TARGET_YEAR)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
