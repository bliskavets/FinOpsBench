import argparse
from tools import (
    list_available_debt_years,
    get_debt_payment_in_thousands,
    sum_numbers,
)

"""
correct_plan.py
----------------
This script implements the reference (ground-truth) reasoning path that an
agent is expected to discover by calling the tools provided in tools.py.
It answers the question:
    "what are long term debt payments in the next three years , in thousands?"

Financial context:
The debt-maturity schedule is stated as being "for debt outstanding as of
December 31, 2016".  Consequently, the "next three years" correspond to the
calendar years 2017, 2018 and 2019.

Instead of hard-coding those years, the plan below infers them at run-time
using the tools, mimicking the reasoning an agent must perform:

1. Call list_available_debt_years() to obtain every year present in the
   database.
2. Determine the earliest year in that list; that represents the first
   future year (2017 in the synthetic dataset).
3. Build the list [start_year, start_year + 1, start_year + 2].
4. For each of these years, retrieve the individual payment amounts via
   get_debt_payment_in_thousands(year).
5. Aggregate the three amounts with the helper tool sum_numbers().
6. Write the resulting integer (already denominated in thousands) to the
   requested output file.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Determine the relevant three-year window
    # ------------------------------------------------------------------
    available_years = list_available_debt_years()
    if not available_years:
        raise RuntimeError("No debt maturity years present in the database.")

    start_year = min(available_years)  # The first future year after the 2016 statement date
    target_years = [start_year, start_year + 1, start_year + 2]

    # ------------------------------------------------------------------
    # Step 2: Collect individual payments for each target year
    # ------------------------------------------------------------------
    payments = []
    for yr in target_years:
        try:
            amount_k = get_debt_payment_in_thousands(yr)
            payments.append(amount_k)
        except KeyError:
            # If a particular year is missing, we treat its amount as 0
            payments.append(0)

    # ------------------------------------------------------------------
    # Step 3: Compute the cumulative amount (already in thousands)
    # ------------------------------------------------------------------
    total_k = sum_numbers(payments)

    # ------------------------------------------------------------------
    # Step 4: Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(str(total_k))


if __name__ == "__main__":
    main()
