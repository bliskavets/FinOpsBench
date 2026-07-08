import argparse
from tools_augmented import (
    sum_transactions_by_type,
    get_ending_balance_billion,
    convert_million_to_dollars,
    convert_billion_to_dollars,
    calculate_percentage,
)

"""
correct_plan_augmented.py
=========================
This script follows the *minimal* chain of calls that an intelligent agent has
to discover when it is given only the scenario description and the catalogue of
high-level tools contained in `tools_augmented.py`.

Steps needed to reach the answer
--------------------------------
1. Identify the relevant loan in the narrative – it is the *U.S. Term Loan
   Facility*.
2. Obtain the **total** principal repayments made during 2015 for that loan via
   `sum_transactions_by_type(.., tx_type="principal_payment")`.  The result is
   expressed in **millions** of USD (500.0).
3. Retrieve the year-end outstanding balance for 2015 for the same loan via
   `get_ending_balance_billion(..)` which returns the amount in **billions** of
   USD (2.5).
4. Bring both figures to the same unit (raw dollars) using the dedicated unit
   converters.
5. Compute the ratio and format it as a clean percentage string using the math
   helper.
6. Persist the answer to the path provided through `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 & 2: collect principal repayments (in millions)
    loan_name = "U.S. Term Loan Facility"
    principal_paid_millions = sum_transactions_by_type(loan_name, 2015, "principal_payment")

    # Step 3: obtain ending balance (in billions)
    ending_balance_billions = get_ending_balance_billion(loan_name, 2015)

    # Step 4: unit conversion – bring both to raw dollars
    principal_paid_dollars = convert_million_to_dollars(principal_paid_millions)
    ending_balance_dollars = convert_billion_to_dollars(ending_balance_billions)

    # Step 5: compute percentage
    answer = calculate_percentage(principal_paid_dollars, ending_balance_dollars)

    # Step 6: persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()