import argparse
from tools_augmented import (
    search_metrics,
    get_metric_description,
    list_years_for_metric,
    get_metric_value,
    calculate_percentage_change,
    format_as_percentage,
)


def select_equity_method_revenue_metric() -> str:
    """Identify the metric-code that represents revenues from ≤50 % owned
    equity-method investments.

    Strategy:
    1.  Search the *metrics* table for the keyword "revenue".
    2.  From the candidate metric codes, inspect their descriptions and pick
        the one that simultaneously contains both the terms "50" (or "≤50")
        and "equity" (as in equity method).
    """
    candidate_codes = search_metrics("revenue")
    for code in candidate_codes:
        desc = get_metric_description(code).lower()
        if ("50" in desc or "≤50" in desc) and "equity" in desc and "revenue" in desc:
            return code
    # Fallback – if heuristic fails, raise an explicit error so the test
    # harness surfaces the issue clearly.
    raise RuntimeError("Could not automatically identify the equity-method revenue metric code.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in revenues for ≤50 % owned equity-method investments between 2001 and 2002 using the augmented tool set.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover the correct metric code programmatically.
    # ------------------------------------------------------------------
    revenue_metric = select_equity_method_revenue_metric()  # Expected to be "EQ_REV"

    # ------------------------------------------------------------------
    # 2) Ensure both required years are present for that metric.
    # ------------------------------------------------------------------
    years_available = list_years_for_metric(revenue_metric)
    for yr in (2001, 2002):
        if yr not in years_available:
            raise RuntimeError(f"Year {yr} is not available for metric {revenue_metric}.")

    # ------------------------------------------------------------------
    # 3) Retrieve the underlying revenue figures (USD millions).
    # ------------------------------------------------------------------
    revenue_2001 = get_metric_value(revenue_metric, 2001)
    revenue_2002 = get_metric_value(revenue_metric, 2002)

    # ------------------------------------------------------------------
    # 4) Calculate the percentage change (2001 → 2002).
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(revenue_2001, revenue_2002)

    # ------------------------------------------------------------------
    # 5) Format as a human-readable percentage string.
    # ------------------------------------------------------------------
    answer = format_as_percentage(pct_change)

    # ------------------------------------------------------------------
    # 6) Persist the result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
