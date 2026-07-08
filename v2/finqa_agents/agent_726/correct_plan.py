import argparse
from tools import list_rnd_expense_years, fetch_rnd_expense, compute_percentage_change

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script reproduces the correct answer to the question:
#   "what is the growth rate in research and development expenses from 2012 to 2013?"
# by orchestrating the high-level tools that are available to the agent.
#
# Logical plan (human readable):
#   1. Ask the database which fiscal years have R&D expense data → list_rnd_expense_years().
#   2. Verify that both 2012 and 2013 are contained in that list (defensive step).
#   3. Retrieve the R&D expense for 2012  → fetch_rnd_expense(2012).
#   4. Retrieve the R&D expense for 2013  → fetch_rnd_expense(2013).
#   5. Compute the percentage change from 2012 to 2013 → compute_percentage_change().
#   6. Output the formatted percentage string (e.g. "-18.3%").
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate of R&D expenses from 2012 to 2013 using tools.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: discover which years are available (multi-hop style)
    available_years = list_rnd_expense_years()
    required_years = {2012, 2013}
    if not required_years.issubset(set(available_years)):
        raise RuntimeError("Required years are missing from the R&D expense table.")

    # Step 3 & 4: fetch individual expense figures
    expense_2012 = fetch_rnd_expense(2012)
    expense_2013 = fetch_rnd_expense(2013)

    # Step 5: compute percentage change
    growth_rate_str = compute_percentage_change(expense_2012, expense_2013)

    # Step 6: write answer to the designated output file
    with open(args.output, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    main()
