import argparse
from tools import (
    get_accumulated_amortization_thousands,
    convert_thousands_to_millions,
    get_amortization_expense_millions,
    add_numbers,
)

"""
correct_plan.py
================
Derives the accumulated depreciation (amortisation) balance that will exist at
31-Dec-2006 assuming no disposals – i.e. beginning accumulated balance at
31-Dec-2005 plus the forecasted amortisation expense for 2006.

Steps performed with *tools* so that the trajectory is multi-hop:
 1. Pull the accumulated amortisation for 2005 (thousands of $)
 2. Convert that amount into millions of $
 3. Pull the forecasted 2006 amortisation expense (already millions of $)
 4. Add the two figures together to obtain the 2006 ending balance
"""

def main():
    parser = argparse.ArgumentParser(description="Compute accumulated depreciation at 2006 year-end")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step-1: Beginning accumulated balance (thousands of dollars)
    acc_05_thousands = get_accumulated_amortization_thousands(2005)

    # Step-2: Convert to millions for apples-to-apples addition
    acc_05_millions = convert_thousands_to_millions(acc_05_thousands)

    # Step-3: Forecast amortisation expense for 2006 (millions)
    exp_06_millions = get_amortization_expense_millions(2006)

    # Step-4: Combine the two figures
    acc_06_millions = add_numbers(acc_05_millions, exp_06_millions)

    # Final answer rounded to single decimal place (tools already ensure one-dp)
    answer_str = f"{round(acc_06_millions, 1)}"

    # Persist result
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
