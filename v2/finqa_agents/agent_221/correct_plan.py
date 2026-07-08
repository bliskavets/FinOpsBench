import argparse
from pathlib import Path

# Import the public tools we created earlier
from tools import (
    list_all_available_metrics,
    get_metric_value_for_year,
    calculate_percentage_change,
    format_percentage,
)


TARGET_METRIC_SUBSTRING = "weighted_avg_shares_diluted"  # what we are actually after
YEAR_OLD = 2007
YEAR_NEW = 2008


def choose_metric_name() -> str:
    """Pick the metric that contains the key substring we care about.

    An agent (or our logic here) may not know the exact canonical name. By first
    listing all metrics and selecting the one that matches a known substring we
    emulate a discovery step that an external model would need to perform.
    """
    metrics = list_all_available_metrics()
    # Find first metric containing the desired substring (there should be only one
    # in our minimal DB, but this is robust if distractor metrics are added later)
    for m in metrics:
        if TARGET_METRIC_SUBSTRING in m:
            return m
    raise RuntimeError(
        f"No metric containing '{TARGET_METRIC_SUBSTRING}' was found in the database."
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage change in weighted average shares outstanding "
            "for diluted net EPS from 2007 to 2008 using the provided tools."
        )
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1: Discover the exact metric name to use
    metric_name = choose_metric_name()

    # Step 2: Retrieve the metric values for the two years of interest
    value_2007 = get_metric_value_for_year(metric_name, YEAR_OLD)
    value_2008 = get_metric_value_for_year(metric_name, YEAR_NEW)

    # Step 3: Calculate the percentage change
    pct_change = calculate_percentage_change(value_2007, value_2008)

    # Step 4: Format the result as required (nearest whole percent with sign)
    answer_str = format_percentage(pct_change, round_to=0)

    # Step 5: Persist the answer so the evaluation harness can read it
    output_path = Path(args.output)
    output_path.write_text(answer_str, encoding="utf-8")

    # For convenience when running manually, also print to stdout
    print(answer_str)


if __name__ == "__main__":
    main()
