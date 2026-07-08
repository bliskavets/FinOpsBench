import argparse
from tools import (
    list_share_repurchase_months,
    get_shares_purchased,
    get_average_price,
)

# ---------------------------------------------------------------------------
# correct_plan.py
# ---------------------------------------------------------------------------
# Solves the question:
#   "what is the total cash used for the repurchase of shares during the last
#    three months of the year , ( in millions ) ?"
#
# Available tools (imported from tools.py):
#   - list_share_repurchase_months()          -> List[str]
#   - get_shares_purchased(month)             -> int
#   - get_average_price(month)                -> float
#
# Strategy (multi-hop):
#   1. Ask the database which months have individual share-repurchase data.
#      This returns the three month-labels for the final quarter of the year
#      ("october 1 - 31", "november 1 - 30", "december 1 - 31").
#   2. For each month, retrieve the number of shares repurchased and the
#      average price paid per share.
#   3. For each month, compute the cash outflow = shares * avg_price.
#   4. Sum the three monthly cash outflows to obtain the total cash spent
#      during the quarter (in USD).
#   5. Convert the dollar amount to millions (divide by 1,000,000) and round
#      to one decimal place as is customary in SEC disclosures.
#   6. Write the resulting number (as a string) to the output file.
# ---------------------------------------------------------------------------

def compute_total_cash_used_millions() -> float:
    total_cash_dollars = 0.0
    for month in list_share_repurchase_months():
        shares = get_shares_purchased(month)
        avg_price = get_average_price(month)
        total_cash_dollars += shares * avg_price

    # Convert to millions and round to a single decimal place
    return round(total_cash_dollars / 1_000_000, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer_value = compute_total_cash_used_millions()
    answer_str = f"{answer_value}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
