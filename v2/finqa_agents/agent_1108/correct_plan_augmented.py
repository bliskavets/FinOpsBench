import argparse

from tools_augmented import (
    list_available_metrics,
    list_available_years,
    get_year_id,
    get_metric_id,
    get_metric_value,
    calculate_percentage_decrease,
)


def main(output_path: str) -> None:
    """Compute the percentage decrease in *net_revenue* from 2016 to 2017
    using only the public tools exposed in *tools_augmented.py* and write the
    formatted answer (e.g. "2.7%") to *output_path*.
    The implementation deliberately follows a multi-step path so that each of
    the helper abstractions is exercised (ID resolution ➜ value fetch ➜ math).
    """

    # ------------------------------------------------------------------
    # 1) Make sure our target metric is indeed available in the database.
    #    (This is an extra hop that is not strictly necessary for the math
    #    but demonstrates the intended use of *list_available_* helpers.)
    # ------------------------------------------------------------------
    metrics = list_available_metrics()
    if "net_revenue" not in metrics:
        raise ValueError("The required metric 'net_revenue' is missing from the DB.")

    # ------------------------------------------------------------------
    # 2) Resolve surrogate keys for the fiscal years and the metric.
    # ------------------------------------------------------------------
    years_available = list_available_years()
    if 2016 not in years_available or 2017 not in years_available:
        raise ValueError("Database does not cover the fiscal years 2016 and 2017.")

    year_id_2016 = get_year_id(2016)
    year_id_2017 = get_year_id(2017)
    metric_id = get_metric_id("net_revenue")

    # ------------------------------------------------------------------
    # 3) Fetch the actual numeric amounts.
    # ------------------------------------------------------------------
    revenue_2016 = get_metric_value(year_id_2016, metric_id)
    revenue_2017 = get_metric_value(year_id_2017, metric_id)

    # ------------------------------------------------------------------
    # 4) Compute the percentage decrease and format the answer.
    # ------------------------------------------------------------------
    pct_drop = calculate_percentage_decrease(revenue_2016, revenue_2017, decimals=1)
    answer = f"{pct_drop}%"  # as required, e.g., "2.7%"

    # ------------------------------------------------------------------
    # 5) Persist the result.
    # ------------------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive percent decrease in net revenue between 2016 and 2017 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)
