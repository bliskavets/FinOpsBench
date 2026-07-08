import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    search_segment_by_keyword,
    list_years_for_segment,
    list_metrics_for_segment_year,
    get_metric_value,
)


# -----------------------------------------------------------------------------
# Helper utilities -------------------------------------------------------------
# -----------------------------------------------------------------------------

def _select_unique_segment(keyword: str) -> int:
    """Return *one* segment_id matching the keyword.

    The benchmark DB currently contains a unique business segment whose name
    includes "Space Systems".  In a more general setting, the function picks
    the *first* exact-case-insensitive match; if there is ambiguity, it raises
    to avoid quietly selecting the wrong entity.
    """

    matches = search_segment_by_keyword(keyword)
    if not matches:
        raise ValueError(f"No segment found containing keyword '{keyword}'.")

    # Prefer exact name match when available --------------------------------------------------
    exact = [sid for sid, name in matches if name.lower() == keyword.lower()]
    if len(exact) == 1:
        return exact[0]

    # If multiple exact (unlikely) or multiple fuzzy: request explicit disambiguation ---------
    if len(matches) > 1:
        # For robustness, list candidates in the error message
        names = ", ".join(f"{sid}:{name}" for sid, name in matches)
        raise ValueError(f"Ambiguous keyword '{keyword}'. Candidates: {names}")

    # Only one fuzzy match → accept it
    return matches[0][0]


def _average(nums: List[float]) -> int:
    """Round arithmetic mean to nearest integer (bankers' rounding)."""
    if not nums:
        raise ValueError("Cannot average empty list")
    return int(round(sum(nums) / len(nums)))


# -----------------------------------------------------------------------------
# Core solution logic ----------------------------------------------------------
# -----------------------------------------------------------------------------

def solve_average_operating_profit_2014_2016() -> int:
    """Derive the average Space-Systems operating profit for 2014-2016 inclusive.

    Steps (all via the public tools):
      1. Locate the segment id for "Space Systems" using a keyword search.
      2. List which years exist between 2014 and 2016 for that segment.
      3. For each year:
         a. Discover available metric names (illustrative – not strictly
            required but adds another hop).
         b. Retrieve the numeric value for the "operating_profit" metric.
      4. Compute the rounded average of the three numbers.
    """

    # 1. Segment identification ----------------------------------------------------------------
    segment_id = _select_unique_segment("Space Systems")

    # 2. Enumerate fiscal years ----------------------------------------------------------------
    years = list_years_for_segment(segment_id, 2014, 2016)
    if years != [2014, 2015, 2016]:
        # Guardrail: ensure data completeness – otherwise the DB schema changed.
        raise ValueError(f"Unexpected year set returned: {years}")

    # 3. Gather operating-profit per year -------------------------------------------------------
    profits: List[float] = []
    for yr in years:
        # 3a. Inspect available metrics (extra hop for the agent)
        metrics = list_metrics_for_segment_year(segment_id, yr)
        if "operating_profit" not in metrics:
            raise ValueError(f"operating_profit metric missing for year {yr}")

        # 3b. Fetch the actual metric value
        val = get_metric_value(segment_id, yr, "operating_profit")
        profits.append(val)

    # 4. Average & round -----------------------------------------------------------------------
    return _average(profits)


# -----------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = solve_average_operating_profit_2014_2016()

    with open(args.output, "w") as fp:
        fp.write(str(answer))


if __name__ == "__main__":
    main()