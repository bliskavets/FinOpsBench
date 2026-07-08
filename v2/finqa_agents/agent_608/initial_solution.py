import argparse
import re

# Scenario description and table data hard-coded based on the statement. We parse the needed row
# (10/2/05 to 10/29/05) and compute how many shares could be bought with the maximum
# dollar amount, assuming the same average price per share.

table_raw = [
    {
        "period": "10/2/05 to 10/29/05",
        "total_shares_purchased": "5506400",
        "avg_price_per_share": "$ 21.16",
        "shares_purchased_announced": "5506400",
        "max_amount_remaining": "$ 3367111278",
    },
    {
        "period": "10/30/05 to 11/26/05",
        "total_shares_purchased": "4968768",
        "avg_price_per_share": "$ 22.59",
        "shares_purchased_announced": "4947700",
        "max_amount_remaining": "$ 3257373024",
    },
    {
        "period": "11/27/05 to 12/31/05",
        "total_shares_purchased": "5824970",
        "avg_price_per_share": "$ 23.26",
        "shares_purchased_announced": "5503500",
        "max_amount_remaining": "$ 3128512934",
    },
]

def extract_numeric(value: str) -> float:
    """Remove any non-numeric characters (except the decimal point) and return as float."""
    numeric = re.sub(r"[^0-9.]", "", value)
    if numeric == "":
        return 0.0
    # If the string represents an integer, converting first to int avoids floating inaccuracy.
    if "." in numeric:
        return float(numeric)
    return float(int(numeric))


def compute_shares(period_row):
    avg_price = extract_numeric(period_row["avg_price_per_share"])
    max_amount = extract_numeric(period_row["max_amount_remaining"])
    # Compute number of shares purchasable
    if avg_price == 0:
        raise ValueError("Average price is zero, cannot divide.")
    shares = max_amount / avg_price
    # The question asks for an approximate integer number of shares
    return int(round(shares))


def main():
    parser = argparse.ArgumentParser(description="Initial solution for Motorola share repurchase question")
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Identify the row for the required period
    target_period = "10/2/05 to 10/29/05"
    period_row = next((row for row in table_raw if row["period"] == target_period), None)
    if period_row is None:
        raise RuntimeError("Target period not found in the table data.")

    approx_shares = compute_shares(period_row)
    answer_str = str(approx_shares)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
