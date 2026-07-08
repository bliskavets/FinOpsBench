import argparse
from typing import List

# Import augmented tools
from tools_augmented import (
    resolve_metric_id,
    get_years_for_metric,
    get_metric_value,
    compute_percentage_change,
)


TARGET_METRIC_NAME = "weighted average risk-free interest rate"
REQUIRED_YEARS = (2007, 2008)


def _ensure_years_present(years: List[int]):
    missing = set(REQUIRED_YEARS) - set(years)
    if missing:
        raise ValueError(f"Database does not contain {missing} for the target metric – cannot proceed.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in the weighted average risk-free interest rate from 2007 to 2008 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Resolve the metric name (hop 1)
    metric_id = resolve_metric_id(TARGET_METRIC_NAME)
    if metric_id is None:
        raise ValueError(f"Unable to resolve metric '{TARGET_METRIC_NAME}' in the database.")

    # 2. Discover which years are available (hop 2)
    years_available = get_years_for_metric(metric_id)
    _ensure_years_present(years_available)

    # 3. Retrieve the two annual values (hop 3 & 4)
    rate_2008 = get_metric_value(metric_id, 2008)
    rate_2007 = get_metric_value(metric_id, 2007)

    # 4. Compute percentage change (hop 5)
    pct_change = compute_percentage_change(rate_2008, rate_2007)

    # 5. Format answer with one decimal place keeping sign
    answer = f"{pct_change:.1f}%"

    # 6. Output
    with open(args.output, "w") as f:
        f.write(answer)

    # Echo for debugging (non-blocking)
    print(answer)


if __name__ == "__main__":
    main()
