import argparse

# Import augmented high-level tools
from tools_augmented import (
    get_account_id,
    get_yearly_balance_billion,
    calculate_ratio,
)


def main():
    """Compute the ratio of Mortgage Servicing Rights (MSRS) 2008/2007.

    The augmented DB hides the data inside several tables.  Using the provided
    abstractions we:  (1) look up the internal ID of the MSRS account, (2)
    retrieve the yearly balances for 2008 and 2007, (3) calculate the ratio
    via the helper tool, and (4) persist the answer to the path supplied via
    --output.
    """
    parser = argparse.ArgumentParser(
        description="Derive the MSRS ratio (2008 vs 2007) using augmented tools.")
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 ‑ Identify the account ID for Mortgage Servicing Rights
    # ------------------------------------------------------------------
    msrs_account_id = get_account_id("Mortgage Servicing Rights")

    # ------------------------------------------------------------------
    # Step 2 ‑ Fetch the year-end balances for the relevant years
    # ------------------------------------------------------------------
    balance_2008 = get_yearly_balance_billion(msrs_account_id, 2008)
    balance_2007 = get_yearly_balance_billion(msrs_account_id, 2007)

    # ------------------------------------------------------------------
    # Step 3 ‑ Compute the ratio and round to two decimals
    # ------------------------------------------------------------------
    ratio = calculate_ratio(balance_2008, balance_2007)

    # ------------------------------------------------------------------
    # Step 4 ‑ Persist the result so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
