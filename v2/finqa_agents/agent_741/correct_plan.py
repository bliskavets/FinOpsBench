import argparse
from tools import get_commitment_amount, get_total_commitments


def main():
    """Compute the percentage of 2015 total commitments attributable to operating leases.

    The calculation follows two logical hops:
        1. Fetch the raw dollar amount for operating leases in 2015 via the tool
           `get_commitment_amount`.
        2. Fetch the grand-total of all commitment categories for 2015 via the
           tool `get_total_commitments` and compute the ratio.

    The resulting percentage is rounded to the nearest whole number, as is
    customary in the annual-report context, and written to the requested
    output file.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored")
    args = parser.parse_args()

    YEAR = 2015
    COMMITMENT_TYPE = "operating leases"

    # Hop 1: obtain the specific component amount (in millions of USD).
    operating_leases_amount = get_commitment_amount(YEAR, COMMITMENT_TYPE)

    # Hop 2: obtain the total commitments for the same year (in millions).
    total_commitments = get_total_commitments(YEAR)

    # Calculate the share and round to nearest whole percent.
    percentage = round((operating_leases_amount / total_commitments) * 100)

    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()