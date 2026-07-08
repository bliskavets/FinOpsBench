import argparse

# Import the richer tool-kit that operates on the augmented DB
from tools_augmented import (
    get_balance,
    calculate_percentage_change,
    format_as_percentage,
)

# -----------------------------------------------------------------------------
# Constants that describe exactly **which** balance-sheet item we care about.
# Having them as constants avoids typos and makes the logic self-documenting.
# -----------------------------------------------------------------------------
TARGET_ITEM = "cash_cash_equivalents_and_marketable_securities"
YEAR_CURRENT = 2013
YEAR_PREVIOUS = 2012


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer (string) will be stored",
    )
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # Step-1  Retrieve the two balances from the augmented database.
    #         This still takes *three* logical hops under the hood:
    #         (item_name -> item_id) , (year -> year_id) , (ids -> amount)
    # ----------------------------------------------------------------------
    balance_curr = get_balance(TARGET_ITEM, YEAR_CURRENT)
    balance_prev = get_balance(TARGET_ITEM, YEAR_PREVIOUS)

    # ----------------------------------------------------------------------
    # Step-2  Compute the percentage change (negative == decline).
    # ----------------------------------------------------------------------
    pct_change = calculate_percentage_change(balance_curr, balance_prev)

    # ----------------------------------------------------------------------
    # Step-3  Format as the human-readable percentage string requested.
    # ----------------------------------------------------------------------
    answer = format_as_percentage(pct_change, decimals=1)

    # ----------------------------------------------------------------------
    # Step-4  Persist the answer so the evaluation harness can read it.
    # ----------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
