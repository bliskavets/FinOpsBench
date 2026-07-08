import argparse
from tools import (
    list_available_metrics,
    list_years_for_metric,
    get_metric_amount,
    compute_absolute_difference,
)

METRIC_NAME = "change in unrealized gains on derivative instruments"
YEAR_A = 2006
YEAR_B = 2007

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Make sure the requested metric exists in the DB
    available = list_available_metrics()
    if METRIC_NAME not in available:
        raise ValueError(f"Metric '{METRIC_NAME}' not found in database. Available: {available}")

    # 2. Validate that both target years are present for the metric
    years = list_years_for_metric(METRIC_NAME)
    if YEAR_A not in years or YEAR_B not in years:
        raise ValueError(
            f"Not all required years are present for the metric. Found years: {years}"
        )

    # 3. Retrieve the numeric amounts for each year
    amount_a = get_metric_amount(METRIC_NAME, YEAR_A)
    amount_b = get_metric_amount(METRIC_NAME, YEAR_B)

    if amount_a is None or amount_b is None:
        raise ValueError("Missing amount for one of the years, cannot continue.")

    # 4. Compute the absolute change between the two years
    result = compute_absolute_difference(amount_a, amount_b)

    # 5. Persist the answer
    with open(args.output, "w") as f:
        f.write(str(result))

if __name__ == "__main__":
    main()