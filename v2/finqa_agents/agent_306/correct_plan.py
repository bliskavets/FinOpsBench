import argparse
from tools import (
    search_financial_metrics,
    get_financial_metric_value,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # 1) Discover the exact metric name via a keyword search (first hop)
    possible_metrics = search_financial_metrics(
        "net earnings including earnings attributable"
    )
    if not possible_metrics:
        raise RuntimeError(
            "Could not locate the metric for net earnings including earnings attributable."
        )

    # For this scenario there should be a single precise match, but we defensively
    # pick the first one.
    metric_name = possible_metrics[0]

    # 2) Retrieve the metric values for both fiscal years (second hop)
    value_2018 = get_financial_metric_value(metric_name, 2018)
    value_2017 = get_financial_metric_value(metric_name, 2017)

    # 3) Compute the percentage change (third hop)
    pct_change = calculate_percentage_change(value_2017, value_2018)

    # 4) Format the answer to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # 5) Persist the answer to the designated output path
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()