import argparse
import math

from tools_augmented import (
    resolve_year_to_id,
    fetch_revenue_amount,
)

###############################################################################
# correct_plan_augmented.py
# -----------------------------------------------------------------------------
# Using the *augmented* tool-layer, compute the requested metric:
#   «Considering the year 2014, what is the percentage of intersegment sales
#     concerning total sales?»
# -----------------------------------------------------------------------------
# Required logical path (multi-hop):
#   1) Convert the human year (2014) into the internal surrogate key via
#        → resolve_year_to_id(2014)
#   2) Retrieve the numeric values we need – *intersegment_sales* and
#      *total_sales* – for that year-id with separate calls to
#        → fetch_revenue_amount(year_id, "intersegment_sales")
#        → fetch_revenue_amount(year_id, "total_sales")
#   3) Compute the percentage.  The reference answer (2.45 %) indicates that the
#      figure is *truncated* (floored) to two decimal places rather than
#      rounded.  We therefore replicate that behaviour explicitly.
###############################################################################


def compute_percentage_truncated(numerator: float, denominator: float, digits: int = 2) -> str:
    """Return (numerator / denominator) as a percentage string *truncated* to
    `digits` decimals.  A helper separated from main() to keep logic clear.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")

    raw_pct = (numerator / denominator) * 100.0  # e.g. 2.4556…

    # Truncate: multiply → floor → divide to keep only the desired decimals
    factor = 10 ** digits
    pct_trunc = math.floor(raw_pct * factor) / factor

    return f"{pct_trunc:.{digits}f}%"  # force fixed decimal length


def main(output_path: str):
    # Step 1 – resolve year
    year_id = resolve_year_to_id(2014)

    # Step 2 – fetch required revenues
    intersegment_sales = fetch_revenue_amount(year_id, "intersegment_sales")
    total_sales = fetch_revenue_amount(year_id, "total_sales")

    # Step 3 – compute final answer with truncation
    answer = compute_percentage_truncated(intersegment_sales, total_sales, digits=2)

    # Persist answer
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    main(args.output)
