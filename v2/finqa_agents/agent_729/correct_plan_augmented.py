import argparse
from typing import List, Tuple

# Import ONLY the sanctioned tools from the augmented toolkit
from tools_augmented import (
    list_accounts,
    get_allowance_end_balance,
    compute_percentage_change,
)


# ---------------------------------------------------------------------------
# Helper – discover the account code for Accounts-Receivable Allowance (AR-ALW)
# ---------------------------------------------------------------------------

def _find_ar_allowance_account() -> str:
    """Return the *account_code* that contains the words "Accounts Receivable".

    We intentionally do not hard-code the string "AR-ALW" so that the logic
    demonstrates an extra reasoning hop via *list_accounts()*.
    """
    accounts: List[Tuple[str, str]] = list_accounts()
    for code, name in accounts:
        if "receivable" in name.lower():
            return code  # expected to be "AR-ALW"
    raise RuntimeError("Could not locate the Accounts-Receivable Allowance account in the ledger.")


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def main(output_path: str):
    # 1. Discover the correct account code dynamically (adds an extra hop)
    ar_allowance_code = _find_ar_allowance_account()

    # 2. Fetch the year-end ("END") balances for 2010 and 2009 via the journal helper
    balance_2010 = get_allowance_end_balance(ar_allowance_code, 2010)
    balance_2009 = get_allowance_end_balance(ar_allowance_code, 2009)

    # 3. Compute the percentage change using the numeric utility
    pct_change = compute_percentage_change(balance_2010, balance_2009)

    # 4. Format the answer to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # 5. Persist the result so the evaluation harness can read it
    with open(output_path, "w") as f:
        f.write(answer)


# Entry-point boilerplate ----------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented) – compute allowance balance change from 2009 to 2010.")
    parser.add_argument("--output", required=True, help="Path to the file where the final answer will be written.")
    args = parser.parse_args()
    main(args.output)
