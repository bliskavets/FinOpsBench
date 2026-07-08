import argparse
from pathlib import Path

# Import augmented tools -----------------------------------------------------
from tools_augmented import (
    list_business_units,
    list_available_metrics,
    get_years_for_metric,
    get_amount_for_event,
)

"""
correct_plan_augmented.py
────────────────────────
Reference implementation that follows the *same* reasoning chain an autonomous
LLM-agent is expected to perform when equipped with the augmented tool-set.
It purposely takes multiple hops even though a shorter hard-coded route would
be possible.
Target question:
    "What was the ratio of the increase in the operating profit for m&fc to
     pt&ts?"
Logical steps
-------------
1. Enumerate all business units → verify that both "M&FC" and "PT&TS" exist.
2. For one of the units (M&FC) inspect the list of available *metrics* to learn
   the exact spelling of the operating-profit metric (expected: "operating_profit").
3. For each target unit:
   a. Query all *years* that recorded an *increase* of *operating_profit*.
   b. Pick the *latest* year (max).
   c. Fetch the *amount* (in millions) for that (unit, metric, direction, year).
4. Compute the ratio (M&FC / PT&TS).
5. Output the ratio as an integer if it divides exactly.
"""

def fetch_latest_increase(unit_name: str) -> float:
    """Helper that returns the *amount_million* of the latest
    operating-profit *increase* for the specified *unit_name*."""
    # Discover the canonical metric name via the tools (step 2) --------------
    metrics = list_available_metrics(unit_name)
    if "operating_profit" not in metrics:
        raise ValueError(f"Metric 'operating_profit' not found for {unit_name}")

    years = get_years_for_metric(
        unit_name,
        metric="operating_profit",
        direction="increase",
    )
    if not years:
        raise ValueError(f"No operating-profit increases recorded for {unit_name}")

    latest_year = max(years)

    amount = get_amount_for_event(
        unit_name,
        metric="operating_profit",
        direction="increase",
        year=latest_year,
    )
    if amount is None:
        raise ValueError(
            f"Could not retrieve amount for {unit_name} {latest_year} increase"
        )
    return amount


def main():
    # 1. Verify business-unit existence -------------------------------------
    units = list_business_units()
    for expected in ("M&FC", "PT&TS"):
        if expected not in units:
            raise ValueError(f"Required business unit missing: {expected}")

    # 3. Retrieve latest increases ------------------------------------------
    mfc_inc = fetch_latest_increase("M&FC")
    ptts_inc = fetch_latest_increase("PT&TS")

    # 4. Compute ratio -------------------------------------------------------
    ratio = mfc_inc / ptts_inc

    # 5. Formatting ----------------------------------------------------------
    if abs(ratio - round(ratio)) < 1e-9:
        answer = str(int(round(ratio)))
    else:
        answer = f"{ratio:.6f}".rstrip("0").rstrip(".")

    # CLI I/O ---------------------------------------------------------------
    parser = argparse.ArgumentParser("Correct plan (augmented)")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
