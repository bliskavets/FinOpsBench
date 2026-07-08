import argparse

from tools_augmented import (
    list_account_names,
    find_account_id,
    get_ending_balance,
    compute_percentage_change,
    format_percentage,
)

"""
correct_plan_augmented.py
-------------------------
This script implements the *gold* reasoning chain that an ideal agent should
follow when interacting with the **augmented** environment.  It relies solely
on the public helpers in `tools_augmented.py` (i.e.
the same interface an agent receives) and therefore demonstrates that the
answer is reachable without privileged access.

Logical steps:
1. Discover the name of the relevant account (here we search for the canonical
   string "Allowance for Doubtful Accounts") from the complete chart of
   accounts.
2. Resolve the numeric `account_id` for that account.
3. Retrieve ending balances for FY-2006 and FY-2007 via `get_ending_balance`.
4. Compute the percentage change and format it for reporting.
5. Persist the result to the path provided via `--output`.
"""

def main():
    parser = argparse.ArgumentParser(description="Compute the allowance % change (augmented).")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Identify the correct account.
    # ------------------------------------------------------------------
    target_account_name = "Allowance for Doubtful Accounts"

    # Optional defensive check: ensure the account is indeed present.
    if target_account_name not in list_account_names():
        raise RuntimeError("Target account not found in the database chart of accounts.")

    account_id = find_account_id(target_account_name)

    # ------------------------------------------------------------------
    # Step 2 – Pull required year-end balances.
    # ------------------------------------------------------------------
    balance_2006 = get_ending_balance(account_id, 2006)
    balance_2007 = get_ending_balance(account_id, 2007)

    # ------------------------------------------------------------------
    # Step 3 – Compute and format percentage change.
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(balance_2006, balance_2007)
    answer = format_percentage(pct_change)

    # ------------------------------------------------------------------
    # Step 4 – Persist result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
