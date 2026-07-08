import argparse
from tools import (
    get_debt_due_within_12_months,
    get_total_company_debt,
    calculate_percentage,
)

"""-------------------------------------------------------------------------
correct_plan.py
-------------------------------------------------------------------------
This script encodes the *authoritative* reference solution for the question

    "What portion of the total debt is due within 12 months?"

It deliberately relies **only** on the public tool functions defined in
`tools.py`.  In other words, if a future agent manages to invoke the exact
same tools in the same order ‒ and performs the same lightweight arithmetic
‒ it will arrive at the correct answer.
-------------------------------------------------------------------------"""

def main():
    # Step 1: fetch the absolute numbers via the exposed database tools
    due_within_12m = get_debt_due_within_12_months()  # $-millions
    total_debt = get_total_company_debt()              # $-millions

    # Step 2: compute the percentage (rounded to one decimal place)
    portion_pct = calculate_percentage(due_within_12m, total_debt, decimals=1)

    # Express the result in the required string format
    return f"{portion_pct}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
