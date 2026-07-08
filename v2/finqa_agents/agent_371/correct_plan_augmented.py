import argparse
from tools_augmented import (
    list_all_reporting_dates,
    get_vehicle_count,
    get_total_fleet_size,
)


TARGET_YEAR = "2014"
TARGET_MONTH_DAY = "12-31"


def pick_reporting_date() -> str:
    """Return the reporting date that matches the disclosure (2014-12-31).

    Instead of hard-coding the value, we deliberately *derive* it by inspecting
    the list of all dates available in the database.  This mimics a realistic
    reasoning chain an agent might implement:
        1. Enumerate every reporting date.
        2. Look for the 31-Dec-2014 snapshot mentioned in the narrative.
    """
    for rdate in list_all_reporting_dates():
        if rdate.startswith(TARGET_YEAR) and rdate.endswith(TARGET_MONTH_DAY):
            return rdate
    raise RuntimeError("Expected 2014-12-31 snapshot not found in the database.")


def compute_residential_share() -> str:
    """Compute the percentage share of residential vehicles on 2014-12-31."""
    # 1️⃣ Identify the correct snapshot date.
    snapshot_date = pick_reporting_date()

    # 2️⃣ Fetch the numerator and denominator via dedicated helper tools.
    residential_count = get_vehicle_count("residential", snapshot_date)
    total_count = get_total_fleet_size(snapshot_date)

    if total_count == 0:
        raise ZeroDivisionError("Total fleet size is zero; cannot compute percentage.")

    percentage = (residential_count / total_count) * 100
    return f"{percentage:.1f}%"  # e.g. "48.1%"


def main():
    parser = argparse.ArgumentParser(description="Compute residential fleet share using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_residential_share()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
