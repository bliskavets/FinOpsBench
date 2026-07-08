import argparse
from tools import (
    list_contractual_obligation_categories,
    get_total_for_category,
    get_overall_contractual_obligations_total,
    calculate_percentage,
)


def find_pension_category() -> str:
    """Return the exact category name that refers to pension obligations."""
    for cat in list_contractual_obligation_categories():
        # Using a simple heuristic: the right row contains the word "pension"
        if "pension" in cat.lower():
            return cat
    raise RuntimeError("Pension category not found in contractual obligations table")


def derive_answer() -> str:
    # Step 1: identify the correct category name for pension-related obligations
    pension_category = find_pension_category()

    # Step 2: retrieve the dollar totals
    pension_total = get_total_for_category(pension_category)
    overall_total = get_overall_contractual_obligations_total()

    # Step 3: compute the percentage (rounded to the nearest whole number)
    return calculate_percentage(pension_total, overall_total, round_to=0)


def main(output_path: str):
    answer = derive_answer()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()
    main(args.output)
