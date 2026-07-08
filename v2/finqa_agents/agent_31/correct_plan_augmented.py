import argparse
from statistics import mean

from tools_augmented import (
    list_metric_codes_for_year,
    list_quarters_for_year_and_metric,
    get_metric_value,
)


TARGET_METRIC = "revenue_pct"  # the metric we need to average
TARGET_YEAR = 2016


def compute_average_revenue(year: int) -> str:
    """Derive the average value of *revenue_pct* across all quarters for *year*.

    Multi-hop procedure:
        1. Discover which metrics are recorded for the year (tool #1).
        2. Verify that our target metric (revenue_pct) exists.
        3. List quarters that have that metric (tool #2).
        4. Fetch the metric value for each quarter individually (tool #3).
        5. Average and format the result.
    """
    # 1. Which metrics exist for the year?
    metrics_available = list_metric_codes_for_year(year)
    if TARGET_METRIC not in metrics_available:
        raise RuntimeError(
            f"Expected metric '{TARGET_METRIC}' not found for year {year}. Available: {metrics_available}"
        )

    # 2. Enumerate quarters that contain this metric (should be 4 but we stay generic).
    quarters = list_quarters_for_year_and_metric(year, TARGET_METRIC)
    if not quarters:
        raise RuntimeError(f"No quarters with metric '{TARGET_METRIC}' for year {year}.")

    # 3. Retrieve every quarterly value.
    values = [get_metric_value(year, q, TARGET_METRIC) for q in quarters]

    # 4. Compute arithmetic mean and format as integer percentage string.
    avg_pct = mean(values)
    return f"{int(round(avg_pct))}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute average revenue percentage for 2016 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Output file to write the answer.")
    args = parser.parse_args()

    answer = compute_average_revenue(TARGET_YEAR)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
