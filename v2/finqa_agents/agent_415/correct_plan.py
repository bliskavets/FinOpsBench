import argparse
from tools import (
    get_income_statement_metric,
    get_earnings_per_share,
)


def compute_outstanding_shares(year: int = 2007) -> float:
    """Compute the approximate number of outstanding shares (in thousands).

    Steps:
    1. Retrieve net income for the given year from the synthetic DB.
    2. Retrieve the corresponding basic EPS figure.
    3. Because net income is stored in *thousands of dollars* and EPS is in
       *dollars per share*, dividing the two gives the number of shares in
       *thousands*.
    4. Round to one decimal place to mirror typical financial-statement
       precision.
    """

    net_income, unit = get_income_statement_metric(year, "net_income")
    eps_basic = get_earnings_per_share(year, eps_type="basic")

    # The database stores net_income as "in thousands of dollars" and EPS is
    # expressed in dollars per share.  Therefore, the division directly yields
    # the count of shares in *thousands*.
    shares_thousands = net_income / eps_basic

    return round(shares_thousands, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_outstanding_shares()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
