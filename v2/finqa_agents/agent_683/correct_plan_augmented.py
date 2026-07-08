import argparse
from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_id,
    list_years_for_metric_id,
    get_metric_amount_by_id,
    compute_absolute_difference,
)

TARGET_KEYWORD = "unrealized"
TARGET_FULL_NAME = "change in unrealized gains on derivative instruments"
YEAR_A = 2006
YEAR_B = 2007


def resolve_target_metric() -> int:
    """Locate the metric_id for the target metric via a keyword search.

    We deliberately *do not* hard-code the metric_id.  Instead we:
        1. search by a distinctive keyword ("unrealized");
        2. from the returned names, pick the exact match we expect;
        3. translate the metric name into its numeric primary key.
    """
    candidates = search_metrics_by_keyword(TARGET_KEYWORD)
    if TARGET_FULL_NAME not in candidates:
        raise ValueError(
            f"Target metric '{TARGET_FULL_NAME}' not found in keyword search. Found: {candidates}"
        )

    metric_id = get_metric_id(TARGET_FULL_NAME)
    if metric_id is None:
        raise ValueError("Database inconsistency: metric_id could not be resolved.")
    return metric_id


def fetch_amounts(metric_id: int):
    """Retrieve the stored amounts for YEAR_A and YEAR_B, performing sanity checks."""
    years_available = list_years_for_metric_id(metric_id)
    for y in (YEAR_A, YEAR_B):
        if y not in years_available:
            raise ValueError(f"Required year {y} missing for metric_id {metric_id}.")

    amount_a = get_metric_amount_by_id(metric_id, YEAR_A)
    amount_b = get_metric_amount_by_id(metric_id, YEAR_B)
    if amount_a is None or amount_b is None:
        raise ValueError("Amounts unexpectedly missing in the database.")
    return amount_a, amount_b


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Resolve the metric of interest
    metric_id = resolve_target_metric()

    # 2. Fetch the relevant yearly figures
    amt_2006, amt_2007 = fetch_amounts(metric_id)

    # 3. Compute absolute change
    result = compute_absolute_difference(amt_2006, amt_2007)

    # 4. Persist answer
    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
