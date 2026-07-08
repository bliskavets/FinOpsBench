import argparse
import os

from tools import (
    get_interest_expense_continuing_ops,
    compute_percent_increase,
)


def main():
    parser = argparse.ArgumentParser(
        description="Determine percent increase of interest expense allocable to continuing operations from 2011 to 2012 using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  Retrieve interest expense figures for 2011 and 2012
    # ------------------------------------------------------------------
    expense_2011 = get_interest_expense_continuing_ops(2011)
    expense_2012 = get_interest_expense_continuing_ops(2012)

    # ------------------------------------------------------------------
    # Step-2  Compute the percent increase between the two years
    # ------------------------------------------------------------------
    percent_increase = compute_percent_increase(expense_2011, expense_2012)

    # ------------------------------------------------------------------
    # Step-3  Format answer (one-decimal place, append "%") and output
    # ------------------------------------------------------------------
    answer = f"{percent_increase:.1f}%"

    # Ensure target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
