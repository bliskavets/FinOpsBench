import argparse

from tools import (
    list_financial_metrics,
    get_financial_metric_amount,
    describe_financial_metric,
)


def compute_percentage(year: int, numerator_metric: str, denominator_metric: str) -> str:
    """Return `<numerator_metric> / <denominator_metric>` for *year* as a percentage
    formatted with two decimal places and a trailing percent sign.
    The function purposefully performs a few hops through the available
    tools so that the reasoning chain mirrors what an agent would have to
    do (i.e., discover the available metrics, confirm they exist, obtain
    their values, then combine them).
    """

    # ------------- Hop 1: discover the available metrics -----------------
    available_metrics = list_financial_metrics(year)

    # ------------- Hop 2: validate that both requested metrics exist -----
    # (We use `describe_financial_metric` purely for the side-effect of
    #   demonstrating an additional tool call and to mimic an agent that
    #   might want a short description before fetching the figure.)
    if numerator_metric.lower() not in [m.lower() for m in available_metrics]:
        raise ValueError(f"'{numerator_metric}' not recorded for year {year}.")
    if denominator_metric.lower() not in [m.lower() for m in available_metrics]:
        raise ValueError(f"'{denominator_metric}' not recorded for year {year}.")

    # Optional informational calls (not strictly required for the math)
    _ = describe_financial_metric(year, numerator_metric)
    _ = describe_financial_metric(year, denominator_metric)

    # ------------- Hop 3: retrieve the actual figures --------------------
    numerator_value = get_financial_metric_amount(year, numerator_metric)
    denominator_value = get_financial_metric_amount(year, denominator_metric)

    # ------------- Final step: compute percentage ------------------------
    percentage = (numerator_value / denominator_value) * 100.0
    return f"{percentage:.2f}%"


def main(output_path: str):
    answer = compute_percentage(
        year=2017,
        numerator_metric="nuclear fuel expenses",
        denominator_metric="net revenue",
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using tools to compute the required percentage.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
