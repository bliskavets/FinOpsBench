import argparse

# Import augmented tools
from tools_augmented import (
    list_metric_names,
    get_yearly_metric_amount,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(description="Compute percent change using augmented tools")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: make sure the desired metric exists in the database.
    # ------------------------------------------------------------------
    available_metrics = list_metric_names()
    metric_name = "balance_end"
    if metric_name not in available_metrics:
        raise RuntimeError(f"Required metric '{metric_name}' not found in DB. Available: {available_metrics}")

    # ------------------------------------------------------------------
    # Step-2: fetch the year-end balances for 2016 and 2018 (unit: million).
    # ------------------------------------------------------------------
    balance_2016 = get_yearly_metric_amount(2016, metric_name, unit="million")
    balance_2018 = get_yearly_metric_amount(2018, metric_name, unit="million")

    # ------------------------------------------------------------------
    # Step-3: compute the percentage increase, rounded to 2 decimals.
    # ------------------------------------------------------------------
    percent_increase = calculate_percentage_change(balance_2016, balance_2018, decimals=2)

    answer = f"{percent_increase}%"

    # Write the answer to disk so that the evaluation harness can pick it up
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
