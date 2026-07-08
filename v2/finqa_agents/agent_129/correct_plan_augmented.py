import argparse

from tools_augmented import (
    list_period_ids_for_fiscal_quarter,
    get_shares_sold,
    get_average_price,
)

# -----------------------------------------------------------------------------
# Correct plan for *augmented* environment
# -----------------------------------------------------------------------------
# The factual information we need is distributed across *three* tables that are
# exposed through three distinct tools.  To obtain the cash-flow impact from the
# sale of Snap-on common stock in Q4-2013 we execute the following algorithm:
#
#   1. Retrieve every period that belongs to fiscal-year 2013, quarter 4.
#   2. For each period, fetch both the number of shares sold *and* the average
#      selling price per share.
#   3. Ignore any period whose average price is obviously incorrect (here
#      defined as > 1,000 USD – the real historical price was ~100 USD).
#   4. Compute `proceeds = shares * price` for each valid period and add them
#      up.
#
# The result equals the cash inflow that will appear in the financing section
# of the cash-flow statement.
# -----------------------------------------------------------------------------

PRICE_UPPER_BOUND = 1_000  # USD


def compute_cash_flow_effect() -> int:
    """Return total cash proceeds from common-stock sales in Q4-2013 (rounded)."""

    total = 0.0

    # Step 1 – obtain candidate period identifiers
    period_ids = list_period_ids_for_fiscal_quarter(2013, 4)

    # Step 2 – gather details and accumulate valid proceeds
    for pid in period_ids:
        shares = get_shares_sold(pid)
        price = get_average_price(pid)

        # Step 3 – filter out nonsensical rows
        if price is None or price > PRICE_UPPER_BOUND:
            continue

        total += shares * price

    # Step 4 – round to nearest whole dollar as typical in financial reporting
    return int(round(total))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_cash_flow_effect()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
