import argparse
from typing import List
from tools_augmented import (
    list_years,
    collect_metric_over_years,
    compute_average,
)

# ---------------------------------------------------------------------------
# Canonical parameters for this task
# ---------------------------------------------------------------------------
SEGMENT_LABEL = "Space Systems"   # Could also be an alias like "Space" or "Space-Sys"
METRIC_NAME = "operating_profit"  # We purposefully use the *name* not the short code
START_YEAR = 2004
END_YEAR = 2006


def solve() -> int:
    """Return the rounded average operating profit for Space Systems 2004-2006."""
    # 1. Enumerate the years of interest (inclusive)
    years: List[int] = list_years(START_YEAR, END_YEAR)

    # 2. Fetch the operating-profit numbers for each year (order preserved)
    profits: List[float] = collect_metric_over_years(
        segment_label=SEGMENT_LABEL,
        metric_code_or_name=METRIC_NAME,
        years=years,
    )

    # 3. Compute the arithmetic mean (floating-point)
    avg_raw: float = compute_average(profits)

    # 4. Round to the nearest integer million
    avg_rounded: int = int(round(avg_raw))
    return avg_rounded


def main(output_path: str) -> None:
    answer = solve()
    with open(output_path, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct augmented plan: average operating profit for Space Systems 2004-2006.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
