import argparse
from tools import get_doors_for_location_on_date, get_total_doors_on_date


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of wholesale doors in Europe as of 2010-04-03"
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    snapshot_date = "2010-04-03"

    # Step 1: fetch doors for Europe on the snapshot date
    europe_doors = get_doors_for_location_on_date("Europe", snapshot_date)

    # Step 2: fetch total doors worldwide on the same date
    total_doors = get_total_doors_on_date(snapshot_date)

    # Step 3: compute the percentage (rounded to nearest whole number)
    percentage = round(europe_doors / total_doors * 100)
    answer = f"{percentage}%"

    # Step 4: write the answer to the requested output path
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
