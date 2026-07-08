import argparse
from tools_augmented import (
    get_debt_due_within_12_months,
    get_total_company_debt,
    calculate_percentage,
)

"""
correct_plan_augmented.py
---------------------------------
Authoritative reference solution that operates on the *augmented* synthetic
finance database via the official toolbox (tools_augmented.py).

Question being answered:
    "What portion of the total debt is due within 12 months?"

The script purposefully limits itself to the high-level helper functions that an
agent is expected to use as well, thereby documenting the minimal chain of
calls necessary to reach the correct answer (4.5%).
"""

def main() -> str:
    # 1) Retrieve absolute figures (USD-millions) from the database
    due_within_12m = get_debt_due_within_12_months()
    total_debt     = get_total_company_debt()

    # 2) Convert to percentage (one decimal place)
    portion_pct = calculate_percentage(due_within_12m, total_debt, decimals=1)

    # 3) Format exactly as expected by downstream evaluators
    return f"{portion_pct}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer_str = main()
    with open(args.output, "w") as f:
        f.write(answer_str)
