import argparse

# Import the high-level helper tools that sit on top of the SQLite DB
# (generated earlier by synthetic_db_generator.py).
import tools

""" -------------------------------------------------------------------------
correct_plan.py
-------------------------------------------------------------------------
This script demonstrates the *reference reasoning path* that an autonomous
agent could follow—by invoking only the officially-exposed tools—to answer the
question:
    "As of December 31, 2015, what percent of the total minimum lease
     payments was due in 2016?"
The goal is to calculate the percentage of total minimum lease payments (the
sum of operating-lease and capital-lease commitments) that are scheduled for
payment in calendar year 2016.

The reasoning chain is intentionally split into several tool invocations:
  1. Fetch the 2016 operating-lease commitment.
  2. Fetch the 2016 capital-lease commitment.
  3. Fetch the *aggregate* operating-lease minimum payments (all years).
  4. Fetch the *aggregate* capital-lease minimum payments (all years).
  5. Combine the figures to compute the requested percentage.
------------------------------------------------------------------------- """

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1 & 2 – 2016 lease commitments (in millions)
    op_2016 = tools.get_operating_minimum_lease_payment("2016")
    cap_2016 = tools.get_capital_minimum_lease_payment("2016")
    due_2016 = op_2016 + cap_2016

    # Step 3 & 4 – total minimum lease payments across *all* years
    total_operating = tools.get_total_operating_minimum_lease_payments()
    total_capital   = tools.get_total_capital_minimum_lease_payments()
    total_all_years = total_operating + total_capital

    # Step 5 – percentage calculation
    percent_due_2016 = (due_2016 / total_all_years) * 100

    # Format to one decimal place, followed by a percent sign
    formatted_answer = f"{percent_due_2016:.1f}%"

    # Persist answer so external test harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(formatted_answer)


if __name__ == "__main__":
    main()
