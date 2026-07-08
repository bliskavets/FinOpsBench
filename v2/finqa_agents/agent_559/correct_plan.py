import argparse
from tools import (
    get_non_operating_income_expense_gaap,
    compute_percent_change,
)


def main(output_path: str):
    """Derive the required percentage change using the public tools and
    persist it to *output_path* as a plain string (e.g., "483%")
    """
    # Step 1: fetch raw GAAP non-operating income (expense) figures
    value_2010 = get_non_operating_income_expense_gaap(2010)
    value_2009 = get_non_operating_income_expense_gaap(2009)

    # Step 2: compute percent change from 2009 → 2010
    pct_change = compute_percent_change(value_2009, value_2010)

    # Step 3: round to nearest integer per expected answer format
    pct_change_rounded = round(pct_change)
    answer_str = f"{pct_change_rounded}%"

    # Step 4: write the answer
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()
    main(args.output)
