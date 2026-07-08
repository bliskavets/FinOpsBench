import argparse

from tools_augmented import (
    resolve_account_from_alias,
    compute_year_over_year_change,
)

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute total depreciation and amortization expense for fiscal year 2005 "
            "using the augmented tool-set and database."
        )
    )
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Identify the correct GL account
    # ------------------------------------------------------------------
    # Instead of hard-coding the canonical account name, deliberately start
    # with a popular *alias*.  This mimics a real analyst who might refer to
    # the account by a shorthand such as “Acc. Depr & Amort.”
    alias = "Acc. Depr & Amort."
    canonical_name = resolve_account_from_alias(alias)

    # ------------------------------------------------------------------
    # Step 2 – Convert the contra-asset roll-forward into the period expense
    # ------------------------------------------------------------------
    expense_2005 = compute_year_over_year_change(
        account_name=canonical_name, newer_year=2005, older_year=2004
    )

    # Persist the answer so that the evaluation harness can pick it up.
    with open(args.output, "w") as f:
        f.write(str(expense_2005))

    return str(expense_2005)


if __name__ == "__main__":
    main()
