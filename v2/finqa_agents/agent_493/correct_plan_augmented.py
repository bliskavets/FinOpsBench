import argparse
from tools_augmented import (
    list_liquidity_account_types,
    get_liquidity_amount,
    get_income_statement_amount,
    compute_percentage,
)

"""
correct_plan_augmented.py
-------------------------
Derives the answer to the target question –
    "what percent cash and equivalents did the interest income generated during 2015?"
using ONLY the public tool functions from `tools_augmented.py`.

High-level steps
1. Determine the total cash & equivalents balance at year-end 2016.  In the
   augmented DB the balance is split across several rows in `liquidity_accounts`.
   We first enumerate all account types that qualify as liquidity for 2016 and
   sum their individual amounts.
2. Fetch the interest income for fiscal year 2015 from the income-statement
   items (category = "other_income", subcategory = "interest_income").
3. Compute the percentage (rounded to 1 decimal place) that 2015 interest
   income represents of the 2016 cash & equivalents balance.
4. Persist the result to the requested output file.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Aggregate cash, cash equivalents & marketable securities for 2016
    # ------------------------------------------------------------------
    liquidity_types_2016 = list_liquidity_account_types(2016)

    total_liquidity_2016 = 0.0
    for acct_type in liquidity_types_2016:
        amount = get_liquidity_amount(2016, acct_type)
        total_liquidity_2016 += amount

    # ------------------------------------------------------------------
    # Step 2: Obtain 2015 interest income
    # ------------------------------------------------------------------
    interest_income_2015 = get_income_statement_amount(
        2015, category="other_income", subcategory="interest_income"
    )

    # ------------------------------------------------------------------
    # Step 3: Compute percentage (1-decimal rounding)
    # ------------------------------------------------------------------
    percentage_val = compute_percentage(interest_income_2015, total_liquidity_2016)

    answer = f"{percentage_val}%"  # format as string with percentage sign

    # ------------------------------------------------------------------
    # Step 4: Write answer to requested location
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
