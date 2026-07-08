import argparse
from tools_augmented import (
    get_company_id,
    get_account_id,
    get_statement_id,
    get_account_balance_by_statement,
    compute_absolute_change,
    convert_change_to_percentage,
)

"""
correct_plan_augmented.py
--------------------------------------------------
Implements the step-by-step deterministic solution for the augmented
synthetic environment.  The reasoning path intentionally chains multiple
"primitive" tools to force a multi-hop solution:

    1. Resolve the company name → company_id.
    2. Resolve the human readable account name ("Goodwill") → account_id.
    3. Resolve (company_id, fiscal_year) → statement_id for 2016 & 2017.
    4. Retrieve the goodwill balance for each statement.
    5. Compute the absolute change (2017 – 2016).
    6. Translate that into a percentage relative to the 2016 baseline.
    7. Round to a single decimal place and write the answer with a "%" sign.

The final answer should match the ground-truth: 16.3%
"""

COMPANY_NAME = "Cadence Design Systems"
ACCOUNT_NAME = "Goodwill"
START_YEAR = 2016
END_YEAR = 2017


def main() -> str:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer.")
    args = parser.parse_args()

    # Step 1 – resolve identifiers.
    company_id = get_company_id(COMPANY_NAME)
    account_id = get_account_id(ACCOUNT_NAME)

    # Step 2 – obtain the relevant financial statement IDs.
    stmt_start = get_statement_id(company_id, START_YEAR)
    stmt_end = get_statement_id(company_id, END_YEAR)

    # Step 3 – fetch goodwill balances (in thousands USD).
    bal_start = get_account_balance_by_statement(stmt_start, account_id)
    bal_end = get_account_balance_by_statement(stmt_end, account_id)

    # Step 4 – arithmetic computations.
    abs_change = compute_absolute_change(bal_start, bal_end)
    pct_increase = convert_change_to_percentage(bal_start, abs_change)

    # Step 5 – final formatting.
    answer = f"{round(pct_increase, 1)}%"  # e.g., "16.3%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)

    return answer


if __name__ == "__main__":
    main()
