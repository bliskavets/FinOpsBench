import argparse

from tools_augmented import (
    list_snapshot_dates,
    get_year_end_snapshot_date,
    get_snapshot_count,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Follow the correct augmented-plan using the provided tools to compute the answer."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Inspect what snapshot dates are present (discovery hop)
    # ------------------------------------------------------------------
    all_dates = list_snapshot_dates()
    # We expect that the database contains year-end snapshots for 2012 and 2013.
    # Nothing guarantees that directly, so we fetch them via the helper.

    # ------------------------------------------------------------------
    # STEP 2 – Resolve the exact snapshot dates for each required year
    # ------------------------------------------------------------------
    dec31_2012 = get_year_end_snapshot_date(2012)
    dec31_2013 = get_year_end_snapshot_date(2013)

    # ------------------------------------------------------------------
    # STEP 3 – Retrieve the non-vested RSU counts from those snapshots
    # ------------------------------------------------------------------
    rsus_2012 = get_snapshot_count(dec31_2012)
    rsus_2013 = get_snapshot_count(dec31_2013)

    # ------------------------------------------------------------------
    # STEP 4 – Calculate the percentage change between the two periods
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(rsus_2012, rsus_2013)

    # Round to nearest whole percent and format as a signed percentage string
    pct_change_rounded = int(round(pct_change))
    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    # ------------------------------------------------------------------
    # STEP 5 – Output the answer so that evaluation can occur
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
