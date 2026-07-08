import argparse
from pathlib import Path

from tools_augmented import (
    resolve_segment_name,
    get_segment_id,
    list_available_metrics,
    list_years_for_metric,
    get_financial_metric_value,
)

# ---------------------------------------------------------------------------
# Helper utilities specific to the *augmented* environment
# ---------------------------------------------------------------------------

def _pick_segment_alias():
    """Return *one* alias for the target segment.

    We deliberately start the reasoning chain from an *alias* ("HN Mobility")
    instead of the canonical name so that the solver must perform an explicit
    resolution step using the provided tool.
    """
    return "HN Mobility"  # alias for "Home and Networks Mobility"


def _determine_target_years(all_years):
    """Filter the list coming from the DB to the 2006–2008 window."""
    return [yr for yr in all_years if 2006 <= yr <= 2008]


def _average(values):
    """Compute the *integer* average (floor division) of numeric inputs."""
    if not values:
        raise ValueError("No numeric values supplied for averaging")
    return sum(values) // len(values)


# ---------------------------------------------------------------------------
# Main routine – mirrors the multi-hop reasoning path an agent should take
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): average segment net sales 2006–2008"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1) Start from an ALIAS and resolve to the canonical segment name ---------
    alias = _pick_segment_alias()
    canonical_name = resolve_segment_name(alias)
    if canonical_name is None:
        raise RuntimeError(f"Could not resolve segment alias '{alias}' to a canonical name")

    # 2) Obtain the *segment_id* primary key for subsequent look-ups ----------
    seg_id = get_segment_id(canonical_name)
    if seg_id is None:
        raise RuntimeError(f"Canonical segment '{canonical_name}' not found in DB")

    # 3) Confirm that the desired financial METRIC exists for this segment ----
    metrics = list_available_metrics(seg_id)
    if "net_sales" not in metrics:
        raise RuntimeError("Metric 'net_sales' not recorded for segment – cannot continue")

    # 4) Discover which fiscal YEARS contain data for that metric -------------
    available_years = list_years_for_metric(seg_id, "net_sales")
    target_years = _determine_target_years(available_years)
    if len(target_years) != 3:
        raise RuntimeError(f"Expected exactly three target years (2006–2008), got {target_years}")

    # 5) Retrieve the net-sales VALUES for each target year -------------------
    values = []
    for yr in target_years:
        val = get_financial_metric_value(seg_id, "net_sales", yr)
        if val is None:
            raise RuntimeError(f"Missing net sales value for year {yr}")
        values.append(int(val))  # stored as REAL but we know they are integers

    # 6) Compute the average ---------------------------------------------------
    avg = _average(values)

    # 7) Persist the answer ----------------------------------------------------
    Path(args.output).write_text(str(avg), encoding="utf-8")


if __name__ == "__main__":
    main()
