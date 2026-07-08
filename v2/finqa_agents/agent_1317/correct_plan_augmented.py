import argparse
from tools_augmented import (
    search_metrics,
    get_available_dates,
    get_metric_value,
    calculate_percentage,
)


def pick_metric(full_keyword: str) -> str:
    """Return the *exact* metric name that contains the supplied keyword.

    A defensive helper: we query the DB for all metrics whose names include the
    keyword (case-insensitive).  If several matches are returned we prioritise
    the one with the shortest name (i.e., the most specific match).  This is a
    deterministic rule sufficient for our tiny dataset.
    """
    matches = search_metrics(full_keyword)
    if not matches:
        raise ValueError(f"No metric found containing '{full_keyword}'.")
    # Choose the shortest textual match – a simple tie-breaker
    return sorted(matches, key=len)[0]


def fetch_snapshot(metric_name: str, target_date: str) -> float:
    """Retrieve the metric's value on *target_date*; fail if date absent."""
    dates = get_available_dates(metric_name)
    if target_date not in dates:
        raise ValueError(
            f"Metric '{metric_name}' does not have a snapshot on {target_date}."
        )
    return get_metric_value(metric_name, target_date)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of unrecognized prior service cost to prepaid pension cost (augmented plan)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Identify the exact metric names via fuzzy search.
    # ------------------------------------------------------------------
    prior_service_metric = pick_metric("unrecognized prior service cost")
    prepaid_pension_metric = pick_metric("prepaid pension cost")

    # ------------------------------------------------------------------
    # Step 2 – Pull the values for 1998-12-31 via the higher-level helpers.
    # ------------------------------------------------------------------
    target_date = "1998-12-31"
    prior_cost_val = fetch_snapshot(prior_service_metric, target_date)
    prepaid_cost_val = fetch_snapshot(prepaid_pension_metric, target_date)

    # ------------------------------------------------------------------
    # Step 3 – Calculate the requested percentage (one decimal place).
    # ------------------------------------------------------------------
    answer = calculate_percentage(prior_cost_val, prepaid_cost_val, decimals=1)

    # Persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
