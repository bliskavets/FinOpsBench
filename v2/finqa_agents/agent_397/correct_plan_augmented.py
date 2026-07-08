import argparse
from typing import List

from tools_augmented import (
    get_segment_id,
    get_metric_id,
    list_years_with_data,
    get_metric_value,
)


def compute_average(values: List[int]) -> int:
    """Return rounded arithmetic mean for a list of ints."""
    if not values:
        raise ValueError("Empty list provided to compute_average")
    return round(sum(values) / len(values))


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average Aeronautics operating profit (in millions) for 2008–2010 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: translate human-friendly names to internal ids
    aeronautics_segment_id = get_segment_id("Aeronautics")
    operating_profit_metric_id = get_metric_id("operating_profit")

    # Step 2: discover which of the target years actually have data
    years = list_years_with_data(
        segment_id=aeronautics_segment_id,
        metric_id=operating_profit_metric_id,
        start_year=2008,
        end_year=2010,
    )

    expected_years = {2008, 2009, 2010}
    if set(years) != expected_years:
        missing = expected_years - set(years)
        raise RuntimeError(f"Missing data for years: {sorted(missing)}")

    # Step 3: fetch individual yearly values
    profits = [
        get_metric_value(aeronautics_segment_id, operating_profit_metric_id, year)
        for year in sorted(years)
    ]

    # Step 4: compute average and output
    average_profit = compute_average(profits)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(average_profit))


if __name__ == "__main__":
    main()
