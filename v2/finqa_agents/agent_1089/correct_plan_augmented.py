import argparse

from tools_augmented import (
    list_action_ids,
    get_buyback_cash_billion,
    get_buyback_shares_million,
)


def compute_average_price(cash_bil: float, shares_mil: float) -> float:
    """Compute average price per share given cash (bn USD) and shares (mn).

    Returns value rounded to one decimal place in USD/share.
    """
    total_cash = cash_bil * 1_000_000_000  # convert billions ➔ dollars
    total_shares = shares_mil * 1_000_000  # convert millions ➔ shares
    avg_price = total_cash / total_shares
    return round(avg_price, 1)


def main():
    parser = argparse.ArgumentParser(description="Compute avg buy-back price for 2015 using augmented tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – identify the corporate-action ID corresponding to the
    #          2015 share-repurchase.
    # ------------------------------------------------------------------
    action_ids = list_action_ids(2015, "repurchase")
    if not action_ids:
        raise RuntimeError("No repurchase action found for 2015 in DB")

    # The synthetic generator guarantees exactly *one* ID for 2015.
    repurchase_id = action_ids[0]

    # ------------------------------------------------------------------
    # Step 2 – fetch the quantitative components tied to that ID.
    # ------------------------------------------------------------------
    cash_bil = get_buyback_cash_billion(repurchase_id)
    shares_mil = get_buyback_shares_million(repurchase_id)

    # ------------------------------------------------------------------
    # Step 3 – convert to an average price.
    # ------------------------------------------------------------------
    average_price = compute_average_price(cash_bil, shares_mil)

    # ------------------------------------------------------------------
    # Step 4 – persist result for evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(average_price))


if __name__ == "__main__":
    main()
