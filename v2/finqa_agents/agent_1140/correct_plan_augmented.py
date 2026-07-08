import argparse
from typing import List

# Import augmented tool abstractions
from tools_augmented import (
    resolve_metric_alias,
    list_years_for_metric,
    get_metric_value,
    calculate_average,
)


def years_in_window(all_years: List[int], start: int, end: int) -> List[int]:
    """Utility: keep only calendar years within [start, end] inclusive."""
    return [y for y in all_years if start <= y <= end]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Resolve the human-readable metric name to its internal ID
    metric_id = resolve_metric_alias("net pension cost")

    # 2. Discover which years have data for this metric
    available_years = list_years_for_metric(metric_id)

    # 3. Keep only the 3-year period 2017–2019
    target_years = years_in_window(available_years, 2017, 2019)
    if len(target_years) != 3:
        raise ValueError("Expected data for exactly three years: 2017, 2018, 2019")

    # 4. Retrieve the numeric value for each of those years
    values = [get_metric_value(metric_id, yr) for yr in target_years]

    # 5. Compute the arithmetic mean
    avg = calculate_average(values)

    # 6. Format to one decimal place as per the reference answer
    answer = f"{avg:.1f}"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()