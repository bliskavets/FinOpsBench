import argparse
from typing import List

# Import the richer tool-set that works with the augmented DB
from tools_augmented import (
    list_all_metrics,
    get_available_years_for_metric,
    filter_years_between,
    get_metric_amount,
    compute_arithmetic_mean,
)


def ensure_metric_exists(metric_name: str) -> None:
    """Guard clause – make sure *metric_name* is present in the DB."""
    all_metrics = list_all_metrics()
    if metric_name not in all_metrics:
        raise ValueError(f"Metric '{metric_name}' not present in database. Available: {all_metrics}")


def fetch_metric_values(metric: str, years: List[int]) -> List[float]:
    """Helper that pulls *metric* values for the provided *years* list."""
    return [get_metric_amount(metric, y) for y in years]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average cash flow (in millions) for 2011–2013 using the augmented tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    target_metric = "cash_flow"

    # ------------------------------------------------------------------
    # Step 1 – sanity-check that 'cash_flow' exists as a metric.
    # ------------------------------------------------------------------
    ensure_metric_exists(target_metric)

    # ------------------------------------------------------------------
    # Step 2 – discover all years that have data for this metric.
    # ------------------------------------------------------------------
    available_years = get_available_years_for_metric(target_metric)

    # ------------------------------------------------------------------
    # Step 3 – keep only the 2011-to-2013 range.
    # ------------------------------------------------------------------
    target_years = filter_years_between(available_years, 2011, 2013)
    required_years = {2011, 2012, 2013}
    if set(target_years) != required_years:
        raise ValueError(
            f"Database does not contain complete cash-flow data for the years {required_years}. Got: {target_years}"
        )

    # ------------------------------------------------------------------
    # Step 4 – fetch the numeric values for each year.
    # ------------------------------------------------------------------
    cash_flow_values = fetch_metric_values(target_metric, sorted(target_years))

    # ------------------------------------------------------------------
    # Step 5 – compute the arithmetic mean.
    # ------------------------------------------------------------------
    avg_cash_flow = compute_arithmetic_mean(cash_flow_values)

    # The expected answer format is an integer number of millions.
    answer_str = str(int(round(avg_cash_flow)))

    # ------------------------------------------------------------------
    # Step 6 – persist the result for downstream evaluation.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
