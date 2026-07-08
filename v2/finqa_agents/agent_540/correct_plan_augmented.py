import argparse

# Import the richer (augmented) tool-set.  We purposefully compose *multiple*
# tools so that the trace shows several hops (ID look-ups ➜ fact retrieval ➜
# numeric calculation ➜ presentation formatting).
from tools_augmented import (
    # enumeration / ID helpers
    find_metric_id,
    find_fiscal_year_id,
    get_metric_value,
    # analytics utilities
    calculate_percentage_change,
    pretty_format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in net sales between 2003 and 2004 using the *augmented* tool-set."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve *net sales* to its internal metric_id (surrogate key).
    # ------------------------------------------------------------------
    metric_id = find_metric_id("net sales")
    if metric_id is None:
        raise RuntimeError("Metric 'net sales' is not present in the financial_metrics table.")

    # ------------------------------------------------------------------
    # 2) Resolve the two fiscal years (2003 & 2004) to their IDs.
    # ------------------------------------------------------------------
    fy_id_2003 = find_fiscal_year_id(2003)
    fy_id_2004 = find_fiscal_year_id(2004)
    if fy_id_2003 is None or fy_id_2004 is None:
        raise RuntimeError("One of the fiscal years (2003 or 2004) is missing from the DB.")

    # ------------------------------------------------------------------
    # 3) Retrieve the *net sales* values for each year via the fact table.
    # ------------------------------------------------------------------
    net_sales_2003 = get_metric_value(fy_id_2003, metric_id)
    net_sales_2004 = get_metric_value(fy_id_2004, metric_id)
    if net_sales_2003 is None or net_sales_2004 is None:
        raise RuntimeError("Net sales values for 2003 or 2004 could not be retrieved.")

    # ------------------------------------------------------------------
    # 4) Compute the raw percentage change.
    # ------------------------------------------------------------------
    pct_change_raw = calculate_percentage_change(net_sales_2003, net_sales_2004)

    # ------------------------------------------------------------------
    # 5) Format according to the question requirements (whole-number %).
    # ------------------------------------------------------------------
    answer = pretty_format_percentage(pct_change_raw, decimals=0)  # expected to be '9%'

    # ------------------------------------------------------------------
    # 6) Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()