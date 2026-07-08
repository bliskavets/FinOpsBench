import argparse
from typing import List

from tools_augmented import (
    list_financial_metrics,
    list_years_for_segment_metric,
    get_financial_value,
)


SEGMENT_CODE = "RMS"  # Rotary & Mission Systems
METRIC_NAME = "net_sales"
TARGET_START_YEAR = 2014
TARGET_END_YEAR = 2016


def ensure_metric_exists():
    """Sanity-check helper so we fail fast if the DB lacks the required metric."""
    metrics = list_financial_metrics()
    if METRIC_NAME not in metrics:
        raise RuntimeError(f"Metric '{METRIC_NAME}' is unexpectedly absent from DB. Available: {metrics}")


def years_to_use() -> List[int]:
    """Return the list of years within the desired inclusive range that have data."""
    available_years = list_years_for_segment_metric(SEGMENT_CODE, METRIC_NAME)
    return [y for y in available_years if TARGET_START_YEAR <= y <= TARGET_END_YEAR]


def compute_average(values: List[int]) -> int:
    if not values:
        raise ValueError("No values provided for average computation")
    avg = sum(values) / len(values)
    return int(round(avg))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # 1. Make sure the metric we need is present
    ensure_metric_exists()

    # 2. Determine which years between 2014 and 2016 have data for RMS net sales
    yrs = years_to_use()

    # 3. Retrieve the net-sales figure for each of these years
    figures = [get_financial_value(SEGMENT_CODE, METRIC_NAME, y) for y in yrs]

    # 4. Compute the rounded average (nearest integer)
    answer = compute_average(figures)

    # 5. Persist
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
