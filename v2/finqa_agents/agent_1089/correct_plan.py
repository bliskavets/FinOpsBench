import argparse

from tools import (
    get_cash_spent_on_buybacks,
    get_number_of_shares_repurchased,
)


def compute_average_price(cash_bil: float, shares_mil: float) -> float:
    """Convert the *billions / millions* pair to *USD-per-share*.

    Parameters
    ----------
    cash_bil : float
        Cash spent on the buy-back, expressed in *billions* of USD.
    shares_mil : float
        Shares repurchased, expressed in *millions* of shares.

    Returns
    -------
    float
        Average price paid per share, rounded to one decimal place.
    """
    total_cash = cash_bil * 1_000_000_000  # → dollars
    total_shares = shares_mil * 1_000_000  # → shares
    avg_price = total_cash / total_shares
    return round(avg_price, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the two ingredients for year-2015 via *separate* tools.
    # ------------------------------------------------------------------
    cash_2015_bil = get_cash_spent_on_buybacks(2015)
    shares_2015_mil = get_number_of_shares_repurchased(2015)

    # ------------------------------------------------------------------
    # 2. Combine them to compute the desired metric.
    # ------------------------------------------------------------------
    average_price = compute_average_price(cash_2015_bil, shares_2015_mil)

    # ------------------------------------------------------------------
    # 3. Persist the result (as plain text) for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(average_price))


if __name__ == "__main__":
    main()
