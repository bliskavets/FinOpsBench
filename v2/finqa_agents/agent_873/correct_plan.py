import argparse
from tools import get_rent_expense_for_year, compute_percentage_change

"""correct_plan.py
This script demonstrates the reference (ground-truth) reasoning chain that
an agent is supposed to discover by composing the available tools.

Steps taken:
1. Retrieve the rent-expense figure for FY 2012 using the database abstraction.
2. Retrieve the rent-expense figure for FY 2011 using the same abstraction.
3. Compute the percentage change via the dedicated helper tool.
4. Round to the nearest whole percent (as is typical for financial-statement
   commentary) and format the answer as a percentage string.
5. Persist the answer to the file supplied via --output so the evaluation
   harness can compare it with the agent’s answer.
"""

def main(output_path: str):
    # Step 1 & 2: Gather the required data points via the tools layer
    rent_2012 = get_rent_expense_for_year(2012)
    rent_2011 = get_rent_expense_for_year(2011)

    # Step 3: Compute the raw percent change
    pct_change_raw = compute_percentage_change(rent_2012, rent_2011)

    # Step 4: Round to the nearest whole percent and format
    pct_change_rounded = round(pct_change_raw)
    answer = f"{pct_change_rounded}%"

    # Step 5: Write the result so the autograder can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute % change in rent expense from 2011 to 2012 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written.")
    args = parser.parse_args()
    main(args.output)
