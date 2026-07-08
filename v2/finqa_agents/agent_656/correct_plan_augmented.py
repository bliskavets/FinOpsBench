import argparse

from tools_augmented import (
    get_transaction_amount,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment
# ---------------------------------------------------------------------------
# 1. Retrieve the opening balance for the Warranty Reserve account in FY-2006
#    via `get_transaction_amount` (txn_type = "opening").  
# 2. Retrieve the corresponding closing balance (txn_type = "closing").
# 3. Feed both figures into `compute_percentage_change` to obtain the percent
#    change formatted with a trailing "%".
# 4. Persist the answer to the path specified by the `--output` CLI argument.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percent change in the company's warranty-reserve "
            "balance for fiscal year 2006 using augmented DB tools."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File where the computed answer is written."
    )
    args = parser.parse_args()

    # Step 1 & 2 – fetch balances (amounts are in thousands but the ratio is unit-free)
    opening_2006 = get_transaction_amount(2006, "opening", "Warranty Reserve")
    closing_2006 = get_transaction_amount(2006, "closing", "Warranty Reserve")

    # Step 3 – compute percentage change
    answer = compute_percentage_change(opening_2006, closing_2006)

    # Step 4 – write answer
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
