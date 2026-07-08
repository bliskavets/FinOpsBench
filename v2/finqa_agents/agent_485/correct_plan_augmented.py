import argparse

from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_range_bounds,
    compute_average,
    format_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average 2018 risk-free rate using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # 1. Ensure the desired metric exists (defensive programming)
    if "risk_free_rate" not in list_available_metrics():
        raise RuntimeError("Metric 'risk_free_rate' not found in database – cannot continue.")

    # 2. Resolve the internal metric id
    metric_id = get_metric_id("risk_free_rate")

    # 3. Retrieve the min / max bounds for the year 2018
    min_val, max_val = get_range_bounds(metric_id, 2018)

    # 4. Compute the arithmetic mean
    avg = compute_average(min_val, max_val)

    # 5. Format as a percentage string
    answer = format_percentage(avg, digits=3)

    # 6. Persist the result for evaluation
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
