import argparse, os

from tools import (
    list_periods_in_quarter,
    get_shares_purchased_for_period,
    average_integer,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the average number of shares repurchased per month for the 3-month period ending 2016-12-31 by using the provided tools.")
    parser.add_argument("--output", required=True, help="File path where the answer should be written")
    args = parser.parse_args()

    # Step-1: Identify the fiscal months that constitute the quarter that ended on 2016-12-31
    quarter_end_iso = "2016-12-31"
    period_labels = list_periods_in_quarter(quarter_end_iso)

    # Step-2: For every fiscal month, fetch the amount of shares repurchased
    shares_each_month = [
        get_shares_purchased_for_period(label)
        for label in period_labels
    ]

    # Sanity: filter out any Nones that could sneak in (e.g., bad label)
    shares_each_month = [s for s in shares_each_month if s is not None]

    # Step-3: Compute the integer (floor) average, exactly as the company reported
    average_shares = average_integer(shares_each_month)

    # Step-4: Persist the result so the evaluation harness can read it
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w") as f:
        f.write(str(average_shares))


if __name__ == "__main__":
    main()
