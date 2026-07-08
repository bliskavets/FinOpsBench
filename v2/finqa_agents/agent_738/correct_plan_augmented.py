import argparse
from tools_augmented import (
    get_core_contractual_categories,
    get_obligation_total_by_category,
)


def calculate_percentage(part: float, whole: float) -> str:
    """Return `part` as a percentage of `whole`, rounded to nearest integer with a % sign."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage.")
    return f"{round((part / whole) * 100)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    fiscal_year = 2007

    # 1. Retrieve the set of categories that constitute the contractual-obligations total
    core_categories = get_core_contractual_categories()

    # 2. Aggregate the total amount across those categories
    total_obligations = 0.0
    for cat in core_categories:
        total_obligations += get_obligation_total_by_category(fiscal_year, cat)

    # 3. Get the long-term-debt portion
    long_term_debt_total = get_obligation_total_by_category(fiscal_year, "long-term debt")

    # 4. Calculate percentage
    answer = calculate_percentage(long_term_debt_total, total_obligations)

    # 5. Output the answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
