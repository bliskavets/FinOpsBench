import argparse

from tools_augmented import (
    get_account_id_by_name,
    get_beginning_balance,
    calculate_percent_change,
)


def main():
    """Follow the multi-step augmented plan to compute the requested percentage decline.

    Logical chain of operations (all via the exposed tools):

    1. Resolve the internal account_id for "Allowance for Doubtful Accounts".
    2. Retrieve that account’s beginning-of-year balances for fiscal-years 2016 and 2017.
    3. Calculate the percent change (a negative result indicates a decline).
    4. Round to one decimal place and append the percent sign, matching reporting
       conventions (e.g., "-5.8%").
    5. Persist the answer to the file path provided via --output so the evaluation
       harness can read it.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # Step 1: locate the account
    allowance_acct_id = get_account_id_by_name("Allowance for Doubtful Accounts")

    # Step 2: pull beginning-of-year balances
    bal_2016 = get_beginning_balance(allowance_acct_id, 2016)
    bal_2017 = get_beginning_balance(allowance_acct_id, 2017)

    # Step 3: compute percentage decline
    percent_decline = calculate_percent_change(bal_2016, bal_2017)

    # Step 4: format answer
    answer = f"{percent_decline:.1f}%"

    # Step 5: write out
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
