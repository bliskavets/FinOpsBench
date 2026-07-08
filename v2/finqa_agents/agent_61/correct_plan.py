import argparse
from tools import (
    get_home_equity_amount_billion,
    get_home_equity_percentage_of_total,
    calculate_total_portfolio_billion,
)


TARGET_DATE = "2014-12-31"  # ISO date for the question context


def derive_total_portfolio_as_of_2014_12_31() -> str:
    """Derive the total loan portfolio (in billions) as of 2014-12-31.

    Steps:
    1. Fetch the home-equity loan portfolio size for the target date.
    2. Fetch the percentage that size represents of the total loan portfolio.
    3. Compute the total loan portfolio using the percentage relationship.
    4. Round to the nearest whole billion and return as string (question expects
       an integer in billions).
    """
    amount_billion = get_home_equity_amount_billion(TARGET_DATE)
    pct_of_total = get_home_equity_percentage_of_total(TARGET_DATE)

    total_billion = calculate_total_portfolio_billion(amount_billion, pct_of_total)

    # Round to nearest integer because the expected answer format is an integer.
    return str(int(round(total_billion)))


def main():
    parser = argparse.ArgumentParser(description="Compute the answer using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    answer = derive_total_portfolio_as_of_2014_12_31()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
