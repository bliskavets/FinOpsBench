import argparse
from datetime import date

# Import the high-level tools created in step-3
from tools import (
    get_director_restricted_stock_shares_awarded,
    get_director_restricted_stock_units_awarded,
    get_remaining_shares_available,
)

def compute_years_remaining() -> float:
    """Compute how many more years the company can continue issuing stock to
    non-management directors *without any additional approvals* if the current
    issuance rate stays constant.

    Formula
    -------
    years_remaining = shares_available / annual_issuance

    where
        annual_issuance = shares_awarded + units_awarded   (for the latest year)
    """
    # Step-1: Determine the most recent annual issuance (FY-2018 in this case)
    shares_awarded_2018 = get_director_restricted_stock_shares_awarded(2018)
    units_awarded_2018  = get_director_restricted_stock_units_awarded(2018)
    annual_issuance = shares_awarded_2018 + units_awarded_2018

    # Step-2: Fetch how many shares remain available for the plan
    shares_available = get_remaining_shares_available(date(2018, 9, 30))

    # Step-3: Compute years remaining and round to one decimal place
    years_remaining = round(shares_available / annual_issuance, 1)
    return years_remaining


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = f"{compute_years_remaining()}"

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
