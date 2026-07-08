import argparse
import math

from tools import (
    fetch_intersegment_sales,
    fetch_total_sales,
)

###############################################################################
# Correct plan implementation (non-agentic)
###############################################################################
# The target: “Considering the year 2014, what is the percentage of
# intersegment sales concerning total sales?”
#
# Required steps (and corresponding tools):
#   1. Get intersegment sales for 2014  -> fetch_intersegment_sales(2014)
#   2. Get total sales for 2014         -> fetch_total_sales(2014)
#   3. Compute percentage               -> (value1 / value2) * 100
#   4. Express with two-decimal string (truncate, not round) + "%" suffix.
###############################################################################


def compute_percentage(year: int) -> str:
    """Return the percentage of intersegment sales vs. total sales for *year*.

    The specification’s official answer (2.45 %) indicates that values are
    truncated (floored) to two decimals instead of classical rounding. We
    replicate this behaviour for full consistency.
    """
    intersegment = fetch_intersegment_sales(year)
    total = fetch_total_sales(year)

    if total == 0:
        raise ZeroDivisionError("Total sales is zero – cannot compute percent.")

    raw_pct = (intersegment / total) * 100  # e.g. 2.4553…

    # Truncate to two decimals (floor for positives) to match reference.
    pct_trunc = math.floor(raw_pct * 100) / 100.0  # → 2.45

    return f"{pct_trunc:.2f}%"  # formatted with exactly two decimals


def main(output_path: str):
    answer_str = compute_percentage(2014)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write answer")
    args = parser.parse_args()

    main(args.output)
