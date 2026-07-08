import argparse
from tools import get_vesting_shares, get_total_outstanding_restricted_shares


def calculate_percentage_after_2021() -> str:
    """Compute the percentage of restricted shares scheduled to vest after 2021.

    Uses the helper tools exposed in tools.py to fetch the relevant share counts and
    returns the percentage as a whole-number string with a percent sign, e.g. "1%".
    """
    # 1. Shares that vest after 2021 are grouped in the special bucket named
    #    "thereafter" in our synthetic database.
    shares_after_2021 = get_vesting_shares("thereafter")

    # 2. Retrieve the total outstanding restricted shares (denominator).
    total_outstanding = get_total_outstanding_restricted_shares()

    if total_outstanding == 0:
        raise ValueError("Total outstanding shares cannot be zero.")

    # 3. Calculate percentage and round to the nearest whole number, as is typical
    #    in financial disclosures.
    percentage = round((shares_after_2021 / total_outstanding) * 100)

    # 4. Return the formatted result.
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the answer for the restricted shares question.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_percentage_after_2021()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()