import argparse
from pathlib import Path

from tools_augmented import (
    list_business_segments,
    get_segment_id,
    list_fiscal_years,
    resolve_metric_code,
    get_metric_value,
    calculate_average,
)

def main() -> None:
    """Derive the average Aeronautics operating-profit for 2013-2015 using
    ONLY the high-level helper tools exposed in *tools_augmented.py*.
    The algorithm deliberately mirrors how an autonomous agent would need to
    reason through the database’s indirection layers:
        1. Identify the correct business segment ("Aeronautics") and map it to
           its internal `segment_id`.
        2. Discover the canonical `metric_code` representing "Operating profit".
        3. Determine which fiscal years exist, then isolate 2013-2015.
        4. Pull the metric value for each (segment_id, year, metric_code).
        5. Compute the arithmetic mean rounded to one decimal place.
    The final numeric answer is written to the file supplied via `--output`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the business segment ----------------------------------
    # ------------------------------------------------------------------
    segments = list_business_segments()  # e.g. ["Aeronautics", "Missiles", ...]
    if "Aeronautics" not in segments:
        raise RuntimeError("Expected 'Aeronautics' segment missing from DB")
    aeronautics_id = get_segment_id("Aeronautics")

    # ------------------------------------------------------------------
    # 2) Resolve the metric code for Operating Profit -------------------
    # ------------------------------------------------------------------
    oper_profit_code = resolve_metric_code("Operating profit")  # -> 'OPER_PROFIT'

    # ------------------------------------------------------------------
    # 3) Identify the target fiscal years -------------------------------
    # ------------------------------------------------------------------
    years = list_fiscal_years()
    target_years = [yr for yr in years if 2013 <= yr <= 2015]
    if len(target_years) != 3:
        raise RuntimeError(
            "Database should contain exactly the three years 2013-2015; "
            f"found {sorted(target_years)}"
        )

    # ------------------------------------------------------------------
    # 4) Gather operating-profit figures --------------------------------
    # ------------------------------------------------------------------
    profits = [
        get_metric_value(aeronautics_id, year, oper_profit_code) for year in target_years
    ]

    # ------------------------------------------------------------------
    # 5) Compute the average --------------------------------------------
    # ------------------------------------------------------------------
    average_profit = calculate_average(profits)  # already 1-dp rounding inside

    # ------------------------------------------------------------------
    # 6) Persist the answer ---------------------------------------------
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(average_profit))


if __name__ == "__main__":
    main()
