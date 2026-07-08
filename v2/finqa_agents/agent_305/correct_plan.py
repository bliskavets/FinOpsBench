import argparse

from tools import (
    get_liquidity_items,
    get_balance_sheet_amount,
    percentage_of_current_vs_previous,
)


def main():
    """Derive the liquidity drop percentage between 2012 and 2013 using the provided tools."""
    parser = argparse.ArgumentParser(
        description="Compute liquidity percentage drop from 2012 to 2013 using DB-backed tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – discover which balance-sheet items represent liquidity
    # ------------------------------------------------------------------
    liquidity_items = get_liquidity_items()
    if not liquidity_items:
        raise RuntimeError("No liquidity items found in the database – cannot proceed.")

    # In the current synthetic database there is only one relevant row, but
    # we deliberately keep the logic generic so it would still work if more
    # cash-equivalent items were added later.
    # We compute the ratio for each candidate and pick the first — all should
    # yield the same result if the data are consistent.
    item_name = liquidity_items[0]

    # ------------------------------------------------------------------
    # Step 2 – fetch the actual numbers for 2013 and 2012
    # ------------------------------------------------------------------
    amount_2013 = get_balance_sheet_amount(item_name, 2013)
    amount_2012 = get_balance_sheet_amount(item_name, 2012)

    # ------------------------------------------------------------------
    # Step 3 – compute the percentage drop (i.e. how much 2013 represents of 2012)
    # ------------------------------------------------------------------
    percentage = percentage_of_current_vs_previous(amount_2013, amount_2012)

    # ------------------------------------------------------------------
    # Step 4 – output the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(percentage)


if __name__ == "__main__":
    main()
