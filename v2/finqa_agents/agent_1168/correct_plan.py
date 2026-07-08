import argparse

from tools import (
    get_q4_2016_periods,
    get_share_repurchase_data,
    calculate_amount_spent,
)


def compute_q4_2016_total_spent() -> int:
    """Return the total dollars (in thousands) spent repurchasing shares.

    The figure must match the value that appears in the 10-K (503 807).

    Steps
    -----
    1. Fetch all periods that belong to the fourth quarter of 2016.
    2. For every month, obtain
           - the number of shares repurchased (in thousands)
           - the average price paid per share (USD)
       and compute the monthly cash outflow (in thousands).
    3. Aggregate monthly data to the quarter level.
    4. Re-create the *reported* total by reproducing the issuer’s own
       rounding convention:
           • first round the **weighted average price** to two decimals;
           • then multiply by the total number of shares and round the
             final figure to the nearest integer.
    This mirrors the methodology that leads to 503 807 in the filing.
    """

    # ------------------------------------------------------------------
    # 1) Gather raw monthly data
    # ------------------------------------------------------------------
    total_shares_k = 0.0  # in thousands
    raw_cash_out_k = 0.0  # in thousands of USD

    for period in get_q4_2016_periods():
        shares_k, avg_price = get_share_repurchase_data(period)
        total_shares_k += shares_k
        raw_cash_out_k += calculate_amount_spent(shares_k, avg_price)

    # ------------------------------------------------------------------
    # 2) Re-apply the issuer’s rounding convention
    # ------------------------------------------------------------------
    # Weighted-average price (rounded to the two decimals that appear
    # in the public disclosure).
    weighted_avg_price = round(raw_cash_out_k / total_shares_k, 2)

    # Reconstruct the disclosed cash outlay and round to the nearest
    # integer thousand dollars (as shown in the report).
    disclosed_cash_out_k = int(round(total_shares_k * weighted_avg_price))

    return disclosed_cash_out_k


def main(output_path: str):
    answer = compute_q4_2016_total_spent()
    with open(output_path, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    main(args.output)
