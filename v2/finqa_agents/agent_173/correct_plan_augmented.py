import argparse
from tools_augmented import (
    list_companies,
    list_metrics,
    get_metric_value,
    calculate_percentage_change,
    format_percentage,
)


def resolve_lmco_ticker() -> str:
    """Return the ticker symbol for Lockheed Martin Corporation using the
    list_companies() tool.  This indirection demonstrates how an agent can
    discover the correct ticker without hard-coding it.
    """
    for ticker, name in list_companies():
        if "Lockheed Martin".lower() in name.lower():
            return ticker
    raise ValueError("Lockheed Martin Corporation not found in companies list.")


def resolve_basic_metric_code() -> str:
    """Return the metric_code that refers to *basic* weighted-average shares.

    We examine the descriptions provided by list_metrics() and pick the one
    containing the keywords "basic" and "weighted-average common shares".
    """
    for code, desc in list_metrics():
        words = desc.lower()
        if "weighted-average common shares" in words and "basic" in words:
            return code
    raise ValueError("Metric for basic weighted-average shares not found.")


def main() -> str:
    # ------------------------------------------------------------------
    # Step 1: Determine identifiers (ticker, metric_code) through helpers
    # ------------------------------------------------------------------
    ticker = resolve_lmco_ticker()          # e.g., "LMCO"
    metric_code = resolve_basic_metric_code()  # e.g., "basic_shares"

    # ------------------------------------------------------------------
    # Step 2: Fetch the raw numbers for 2016 and 2015
    # ------------------------------------------------------------------
    value_2016 = get_metric_value(ticker, metric_code, 2016)
    value_2015 = get_metric_value(ticker, metric_code, 2015)

    # ------------------------------------------------------------------
    # Step 3: Compute and format the percentage change (2015 → 2016)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(value_2016, value_2015)
    answer = format_percentage(pct_change, decimals=1)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the % change in Lockheed Martin's basic weighted-average shares from 2015 to 2016 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to the output file for the answer.")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w") as f:
        f.write(result)
