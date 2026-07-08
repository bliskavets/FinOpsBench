import argparse
from tools import list_q4_2013_sale_period_ids, get_sale_detail

# -----------------------------------------------------------------------------
# Correct plan for answering the question
# -----------------------------------------------------------------------------
# The question asks:
#   "How is the cash flow statement from financing activities affected by the
#    sales of common stock during the 4th quarter of 2013?"
#
# Economically, the impact equals the *cash proceeds* received from the stock
# sales that occurred in Q4-2013.  For each sale period we therefore need to
# compute
#       proceeds = shares_sold * average_price_per_share
# and sum these proceeds across all relevant periods.
#
# The database may contain rows with placeholder / nonsense prices that should
# be ignored (e.g. 2,013 USD per share).  As Snap-on’s historical share price
# was nowhere near four-digit territory, we can treat any average price larger
# than 1,000 USD as invalid noise and exclude those rows.
# -----------------------------------------------------------------------------


PRICE_UPPER_BOUND = 1_000  # Anything above is treated as garbage data.

def compute_cash_inflow_q4_2013() -> int:
    """Return the total cash proceeds (rounded to the nearest dollar)."""

    total_proceeds = 0.0

    # Step 1: obtain all sale-period identifiers that fall wholly inside Q4-2013
    period_ids = list_q4_2013_sale_period_ids()

    # Step 2: iterate over the periods, retrieve details and accumulate proceeds
    for pid in period_ids:
        shares_sold, avg_price = get_sale_detail(pid)

        # Skip obviously bogus rows
        if avg_price is None or avg_price > PRICE_UPPER_BOUND:
            continue

        total_proceeds += shares_sold * avg_price

    # The answer is expected as an integer (nearest dollar)
    return int(round(total_proceeds))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_cash_inflow_q4_2013()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()