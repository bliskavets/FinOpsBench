import argparse
from tools import (
    get_total_shares_repurhased,
    get_total_amount_spent_on_repurchase,
)


def compute_average_price(report_date: str) -> float:
    """Compute the average share-price paid for the company’s repurchased
    shares as of the given report_date.

    Both inputs are expressed in *millions* (shares, dollars).  The average
    price per share therefore is:
        (total dollars / total shares)  [units: $ per share]
    """
    shares_mil = get_total_shares_repurhased(report_date)
    dollars_mil = get_total_amount_spent_on_repurchase(report_date)

    if shares_mil is None or dollars_mil is None:
        raise ValueError(
            f"Required data missing for report date {report_date}: "
            f"shares={shares_mil}, dollars={dollars_mil}"
        )
    if shares_mil == 0:
        raise ZeroDivisionError("Total shares repurchased is zero; cannot compute average price.")

    avg_price = dollars_mil / shares_mil  # dollars/share (both in millions -> units cancel)
    # Round to one decimal place as in the disclosure (34.0)
    return round(avg_price, 1)


def main():
    parser = argparse.ArgumentParser("Compute average share price of repurchased shares")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # The question asks for the figure "as of October 30, 2010"
    report_date = "2010-10-30"  # ISO representation of that date
    answer = compute_average_price(report_date)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()