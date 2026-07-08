import argparse
from tools import list_retirement_plans, get_available_years, get_obligation_amount, compute_percentage_change

"""
correct_plan.py
----------------
This script demonstrates, step-by-step, one logically sound way to answer the
question:

    "What is the percentage increase in obligation for the MRRP from 2011 to 2012?"

It works exclusively through the public tools exposed in tools.py – the same
APIs that will be available to a future autonomous agent.  The script performs
multiple hops:

1. Discover which retirement plans exist (list_retirement_plans).
2. Verify that the plan of interest ("mrrp") is present.
3. Ask which fiscal years have recorded obligations (get_available_years).
4. Retrieve the numeric obligation amounts for 2011 and 2012
   (get_obligation_amount).
5. Compute the percentage increase using the helper tool
   (compute_percentage_change).

Finally, the answer string (e.g. "5.1%") is written to the file supplied via
--output.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer string")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discover available plans and select the MRRP
    # ------------------------------------------------------------------
    plans = [p.lower() for p in list_retirement_plans()]
    if "mrrp" not in plans:
        raise RuntimeError("Expected plan 'mrrp' not found in database. Available: " + ", ".join(plans))
    plan_name = "mrrp"

    # ------------------------------------------------------------------
    # Step 2 – find the years we care about and sanity-check availability
    # ------------------------------------------------------------------
    years = get_available_years(plan_name)
    needed_years = {2011, 2012}
    if not needed_years.issubset(set(years)):
        missing = needed_years.difference(set(years))
        raise RuntimeError(f"Missing obligation data for years: {missing} in plan '{plan_name}'.")

    # ------------------------------------------------------------------
    # Step 3 – retrieve numeric obligation amounts
    # ------------------------------------------------------------------
    obligation_2011 = get_obligation_amount(plan_name, 2011)
    obligation_2012 = get_obligation_amount(plan_name, 2012)

    # ------------------------------------------------------------------
    # Step 4 – compute percentage change and persist answer
    # ------------------------------------------------------------------
    answer = compute_percentage_change(obligation_2012, obligation_2011, precision=1)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()