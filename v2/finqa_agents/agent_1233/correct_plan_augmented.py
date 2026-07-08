import argparse
from pathlib import Path

# Import augmented tool layer (built on top of the *augmented* DB)
from tools_augmented import (
    list_categories,
    list_metric_names_in_category,
    list_years_for_metric,
    get_metric_value_for_year,
)

"""
Correct plan – Augmented environment
===================================
We purposefully walk through several abstraction layers so that the solution
mirrors the sequence of tool invocations an autonomous agent is expected to
perform:

1. Discover the existence of the category that is relevant for option-pricing-
   related disclosures ("option pricing model").  We do *not* hard-code the
   category id – we locate it via `list_categories()` to demonstrate traversal.
2. Within that category, enumerate all metrics.  The one we truly care about is
   named "intrinsic value per share".
3. Retrieve the list of fiscal years for which that metric is available.
4. For every year obtain the numeric value.
5. Compute the minimum of the collected values.
6. Return the result as a *plain* string (without decimal point if the value is
   an integer such as 9.0 → "9").
"""

TARGET_CATEGORY = "option pricing model"
TARGET_METRIC   = "intrinsic value per share"


def compute_lowest_intrinsic_value_augmented() -> str:
    # Step 1 – verify that the expected category exists (defensive).
    categories = [c.lower() for c in list_categories()]
    if TARGET_CATEGORY.lower() not in categories:
        raise RuntimeError("Required category not found in the DB – data corruption?")

    # Step 2 – enumerate metrics inside that category.
    metrics_in_cat = [m.lower() for m in list_metric_names_in_category(TARGET_CATEGORY)]
    if TARGET_METRIC.lower() not in metrics_in_cat:
        raise RuntimeError("Target metric not present inside the expected category.")

    # Step 3 – list years for which the metric has values.
    years = list_years_for_metric(TARGET_METRIC)
    if not years:
        raise RuntimeError("No yearly data found for the target metric.")

    # Step 4 – pull values year-by-year (purposefully using the per-year accessor).
    values = []
    for yr in years:
        val = get_metric_value_for_year(TARGET_METRIC, yr)
        if val is None:
            continue  # Should not happen but we guard anyway.
        values.append(float(val))

    if not values:
        raise RuntimeError("Failed to obtain any numeric values for the metric.")

    # Step 5 – aggregate.
    lowest_val = min(values)

    # Step 6 – format for human consumption.
    answer_str = str(int(lowest_val) if lowest_val.is_integer() else lowest_val)
    return answer_str


def main(output: Path):
    answer = compute_lowest_intrinsic_value_augmented()
    output.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute lowest intrinsic value (augmented DB)")
    parser.add_argument("--output", required=True, help="Path where the answer will be stored")
    args = parser.parse_args()

    main(Path(args.output))
