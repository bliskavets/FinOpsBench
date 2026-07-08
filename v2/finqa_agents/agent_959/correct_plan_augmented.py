import argparse
from tools_augmented import (
    list_metrics_for_segment,
    get_available_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
)


SEGMENT = "Technical Solutions"
TARGET_METRIC = "operating_income"


def pick_years(years):
    """Determine the two fiscal years to compare.

    Preference order:
        1. Explicitly use 2017 -> 2018 if both exist (matches the question).
        2. Otherwise, fall back to the most-recent consecutive pair available.
    """
    years_sorted = sorted(years)

    # Primary path: 2017 → 2018
    if 2017 in years_sorted and 2018 in years_sorted:
        return 2017, 2018

    # Fallback: choose the last two consecutive years
    for i in range(len(years_sorted) - 2, -1, -1):
        if years_sorted[i + 1] == years_sorted[i] + 1:
            return years_sorted[i], years_sorted[i + 1]

    raise ValueError("Could not identify a valid pair of consecutive fiscal years to compare.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Verify that the required metric exists for the Technical Solutions segment.
    metrics_available = list_metrics_for_segment(SEGMENT)
    if TARGET_METRIC not in metrics_available:
        raise ValueError(f"Metric '{TARGET_METRIC}' not found for segment '{SEGMENT}'.")

    # 2. Discover which fiscal years have operating-income data.
    years_with_data = get_available_years_for_metric(SEGMENT, TARGET_METRIC)
    if len(years_with_data) < 2:
        raise ValueError("Insufficient yearly data to compute growth rate.")

    prev_year, curr_year = pick_years(years_with_data)

    # 3. Retrieve the metric values for the chosen years.
    prev_income = get_metric_value(SEGMENT, TARGET_METRIC, prev_year)
    curr_income = get_metric_value(SEGMENT, TARGET_METRIC, curr_year)

    # 4. Compute the growth rate (formatted with one decimal place).
    growth_rate_str = calculate_growth_rate(prev_income, curr_income, precision=1)

    # 5. Persist the answer so the evaluation harness can compare it.
    with open(args.output, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    main()
