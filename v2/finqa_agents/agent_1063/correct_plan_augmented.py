import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_business_segments,
    get_segment_id_by_name,
    list_fiscal_years_for_segment,
    get_operating_margin,
    get_net_sales,
    get_backlog,
    average,
)

###############################################################################
#                     Reference solution for the **augmented** DB            #
###############################################################################
# The logic intentionally mirrors the chain-of-thought an agent is expected  #
# to follow, but implemented here as plain Python so that it can be used as  #
# an oracle when grading agentic runs.                                       #
###############################################################################

TARGET_SEGMENT_NAME = "Missiles and Fire Control"  # human-readable label
TARGET_YEARS = [2011, 2012, 2013]
CAPITAL_INTENSITY_MULTIPLE = 3  # same adjustment factor as earlier steps


def fetch_margins(segment_id: int, years: List[int]) -> List[float]:
    """Return operating margins for *segment_id* across *years* (ordered)."""
    return [get_operating_margin(segment_id, y) for y in years]


def fetch_backlog_to_sales_ratios(segment_id: int, years: List[int]) -> List[float]:
    """Compute backlog / net-sales ratio for each *year* (float)."""
    ratios = []
    for y in years:
        backlog = get_backlog(segment_id, y)
        sales = get_net_sales(segment_id, y)
        ratios.append(backlog / sales)
    return ratios


def compute_adjusted_margin(margins: List[float], ratios: List[float]) -> float:
    """Economic margin after subtracting 3× the average backlog-to-sales ratio."""
    avg_margin = average(margins)
    avg_ratio = average(ratios)
    return avg_margin - CAPITAL_INTENSITY_MULTIPLE * avg_ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: locate the segment id for "Missiles and Fire Control".
    # ------------------------------------------------------------------
    if TARGET_SEGMENT_NAME not in list_business_segments():
        raise RuntimeError("Target segment not present in DB – generation error.")
    seg_id = get_segment_id_by_name(TARGET_SEGMENT_NAME)

    # ------------------------------------------------------------------
    # Step-2: verify the fiscal-years of interest exist for this segment
    # (defensive – the DB does contain wider ranges).
    # ------------------------------------------------------------------
    available_years = list_fiscal_years_for_segment(seg_id, min(TARGET_YEARS), max(TARGET_YEARS))
    missing = set(TARGET_YEARS) - set(available_years)
    if missing:
        raise RuntimeError(f"DB missing required years: {sorted(missing)}")

    # ------------------------------------------------------------------
    # Step-3: gather raw metrics via tools.
    # ------------------------------------------------------------------
    margins = fetch_margins(seg_id, TARGET_YEARS)
    ratios = fetch_backlog_to_sales_ratios(seg_id, TARGET_YEARS)

    # ------------------------------------------------------------------
    # Step-4: apply capital-intensity adjustment and format answer.
    # ------------------------------------------------------------------
    econ_margin_pct = compute_adjusted = compute_adjusted_margin(margins, ratios)

    answer_str = f"{round(econ_margin_pct, 1)}%"  # one decimal place + percent sign

    # Write out
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()