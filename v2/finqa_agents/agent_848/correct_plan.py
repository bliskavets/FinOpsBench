import argparse
from tools import (
    list_available_metrics,
    get_years_for_metric,
    get_metric_amount,
)


def compute_difference(metric: str, year_newer: int, year_older: int) -> float:
    """Compute the difference (year_newer − year_older) for a given metric.
    This helper demonstrates a multi-hop path:
      1. Discover metrics.
      2. Fetch list of years for the chosen metric.
      3. Retrieve the actual numeric amounts for the two years.
    """

    # 1) Make sure the requested metric exists (case-insensitive check).
    available = [m.lower() for m in list_available_metrics()]
    if metric.lower() not in available:
        raise ValueError(f"Metric '{metric}' not found in database")

    # 2) Ensure the database actually contains both target years.
    yrs = get_years_for_metric(metric)
    if year_newer not in yrs or year_older not in yrs:
        raise ValueError(
            f"Metric '{metric}' missing data for required years {year_newer}/{year_older}"
        )

    # 3) Retrieve the numeric amounts (in billions of dollars).
    amt_newer = get_metric_amount(metric, year_newer)
    amt_older = get_metric_amount(metric, year_older)

    # 4) Compute the difference rounded to one decimal place.
    return round(amt_newer - amt_older, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    target_metric = "proceeds from new securitizations"
    answer = compute_difference(target_metric, 2008, 2007)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()