import argparse

from tools import (
    lookup_dividend_id,
    get_dividend_per_share,
    get_dividend_aggregate_amount,
)


def compute_outstanding_shares(company: str, declaration_date: str) -> int:
    """Return the number of shares (in millions) used to calculate the dividend."""
    # 1️⃣ Identify the dividend row
    dividend_id = lookup_dividend_id(company, declaration_date)
    if dividend_id is None:
        raise ValueError("Dividend record not found for the supplied date")

    # 2️⃣ Retrieve the two key monetary figures
    per_share_usd = get_dividend_per_share(dividend_id)
    aggregate_millions_usd = get_dividend_aggregate_amount(dividend_id)

    if per_share_usd is None or aggregate_millions_usd is None:
        raise ValueError("Incomplete dividend data in DB")

    # 3️⃣ Shares (in millions) = aggregate_millions / per-share_dollars
    shares_millions = aggregate_millions_usd / per_share_usd

    # The division is expected to be an integer for this dataset.
    return int(round(shares_millions))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where answer will be written")
    args = parser.parse_args()

    answer = compute_outstanding_shares("Humana", "2018-11-02")

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()