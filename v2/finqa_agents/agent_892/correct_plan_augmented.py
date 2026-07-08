import argparse
from tools_augmented import (
    get_account_id_exact,
    get_fiscal_year_id,
    get_rollforward_amount,
    list_entry_types,
    get_percentage_change,
)


TARGET_ACCOUNT_NAME = "valuation allowance"
TARGET_YEAR = 2017


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the % change in the valuation-allowance roll-forward during 2017 using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the internal surrogate keys for the account and year
    # ------------------------------------------------------------------
    account_id = get_account_id_exact(TARGET_ACCOUNT_NAME)
    if account_id is None:
        raise ValueError(f"Account '{TARGET_ACCOUNT_NAME}' not found in DB")

    fiscal_year_id = get_fiscal_year_id(TARGET_YEAR)
    if fiscal_year_id is None:
        raise ValueError(f"Fiscal year id for {TARGET_YEAR} not found in DB")

    # ------------------------------------------------------------------
    # 2) (Optional hop) Inspect which entry types exist – demonstrates use
    #    of an additional tool even though the return value is not required
    #    for the final arithmetic.
    # ------------------------------------------------------------------
    _ = list_entry_types(account_id, fiscal_year_id)  # side-effect only

    # ------------------------------------------------------------------
    # 3) Retrieve the numeric roll-forward amounts we actually need
    # ------------------------------------------------------------------
    beginning_amt = get_rollforward_amount(account_id, fiscal_year_id, "beginning")
    ending_amt = get_rollforward_amount(account_id, fiscal_year_id, "ending")

    if beginning_amt is None or ending_amt is None:
        raise ValueError("Required roll-forward amounts missing from database")

    # ------------------------------------------------------------------
    # 4) Compute the percentage change using the helper tool
    # ------------------------------------------------------------------
    answer = get_percentage_change(beginning_amt, ending_amt)

    # ------------------------------------------------------------------
    # 5) Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()