import argparse
from tools_augmented import (
    list_reporting_dates_for_channel,
    get_door_count,
    get_total_doors_for_channel,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of wholesale doors located in the United States and Canada as of 2010-04-03."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1: identify the correct reporting date for the wholesale channel
    # ---------------------------------------------------------------------
    # We query all available reporting dates for the wholesale channel and
    # pick the one that corresponds to fiscal-year 2010 (2010-04-03).
    # The list is returned in ascending order, so we can simply take the
    # earliest date, which we know is the historical one relevant to the
    # question.
    # ---------------------------------------------------------------------
    dates = list_reporting_dates_for_channel("wholesale")
    if not dates:
        raise RuntimeError("No reporting dates found for wholesale channel.")

    # Choose the earliest date (index 0) – expected to be '2010-04-03'
    report_date = dates[0]

    # ---------------------------------------------------------------------
    # Step 2: fetch numerator – doors in United States & Canada on that date
    # ---------------------------------------------------------------------
    us_ca_doors = get_door_count("wholesale", "united states and canada", report_date)

    # ---------------------------------------------------------------------
    # Step 3: fetch denominator – total wholesale doors on the same date
    # ---------------------------------------------------------------------
    total_wholesale_doors = get_total_doors_for_channel("wholesale", report_date)

    # ---------------------------------------------------------------------
    # Step 4: compute the percentage (rounded to whole number)
    # ---------------------------------------------------------------------
    answer = compute_percentage(us_ca_doors, total_wholesale_doors, round_to_int=True)

    # ---------------------------------------------------------------------
    # Step 5: write the answer out
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
