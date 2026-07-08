import argparse
from tools import get_dividend_paid_total, get_dividend_paid_per_share


def compute_issued_shares(year: int) -> float:
    """Compute number of shares (in millions) issued for a given dividend year."""
    total_dividend = get_dividend_paid_total(year)
    per_share_dividend = get_dividend_paid_per_share(year)

    if total_dividend is None:
        raise ValueError(f"Total dividend for year {year} not found in database.")
    if per_share_dividend is None or per_share_dividend == 0:
        raise ValueError(f"Per-share dividend for year {year} not found or is zero.")

    shares_millions = total_dividend / per_share_dividend
    return round(shares_millions, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # We are asked specifically for 2014
    answer = compute_issued_shares(2014)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
