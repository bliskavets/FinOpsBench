import argparse
from tools_augmented import (
    get_aggregate_doors_for_geography_year,
    get_total_doors_for_year,
    calculate_percentage,
)


def main():
    """Derive the answer for the *augmented* environment using only tools.

    Logical steps:
    1. We focus on fiscal year 2011 because the scenario (and the DB rows that
       replicate it) relate to that year.
    2. Retrieve the Europe-specific aggregate door count via
       `get_aggregate_doors_for_geography_year`.
    3. Retrieve the overall total doors for the same year with
       `get_total_doors_for_year`.
    4. Compute the rounded percentage Europe represents of the total by calling
       `calculate_percentage`.
    5. Persist the formatted answer (e.g., "39%") to the path provided via
       `--output` so the evaluation harness can compare it against the agent’s
       output.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # Step 1 & 2 – Europe’s doors (aggregate) for 2011
    year_of_interest = 2011
    europe_doors = get_aggregate_doors_for_geography_year("europe", year_of_interest)

    # Step 3 – Total doors for 2011 (all geographies)
    total_doors = get_total_doors_for_year(year_of_interest)

    # Step 4 – Calculate rounded percentage
    percentage_value = calculate_percentage(europe_doors, total_doors)

    # Step 5 – Format & write
    answer = f"{percentage_value}%"  # e.g. "39%"
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()