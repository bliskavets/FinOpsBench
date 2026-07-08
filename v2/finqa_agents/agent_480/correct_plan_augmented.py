import argparse
from typing import Optional

# Import augmented tools
from tools_augmented import (
    search_facilities_by_keyword,
    get_facility_id,
    list_metrics_for_facility_year,
    get_metric_value,
    calculate_percentage,
)

TARGET_KEYWORDS = ["huntington", "beach"]
REQUIRED_METRICS = {"carrying_value", "impairment_expense"}
YEAR_CANDIDATES = list(range(2005, 2021))  # wider net than needed on purpose


def _locate_facility() -> Optional[str]:
    """Return facility name that contains all TARGET_KEYWORDS (case-insensitive)."""
    # Start with first keyword, then progressively filter
    candidates = set(search_facilities_by_keyword(TARGET_KEYWORDS[0]))
    for kw in TARGET_KEYWORDS[1:]:
        candidates &= set(search_facilities_by_keyword(kw))
    # Return deterministic choice (sorted for reproducibility)
    return sorted(candidates)[0] if candidates else None


def _find_year_with_required_metrics(fid: int) -> Optional[int]:
    """Return the first fiscal year that has BOTH required metrics for facility."""
    for yr in YEAR_CANDIDATES:
        metrics = set(list_metrics_for_facility_year(fid, yr))
        if REQUIRED_METRICS.issubset(metrics):
            return yr
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where answer will be written.")
    args = parser.parse_args()

    # 1) Identify the facility of interest
    facility_name = _locate_facility()
    if facility_name is None:
        raise ValueError("Huntington Beach facility not found in database.")

    # 2) Resolve its internal ID
    fid = get_facility_id(facility_name)
    if fid is None:
        raise ValueError("Failed to resolve facility ID.")

    # 3) Locate the fiscal year that contains both metrics
    year = _find_year_with_required_metrics(fid)
    if year is None:
        raise ValueError("Could not find year with both carrying value and impairment expense.")

    # 4) Retrieve the numeric values
    carrying_val = get_metric_value(fid, year, "carrying_value")
    impairment_val = get_metric_value(fid, year, "impairment_expense")

    # 5) Compute percentage write-down
    pct = calculate_percentage(impairment_val, carrying_val, decimals=1)
    if pct is None:
        raise ValueError("Computation of percentage failed due to invalid data.")

    answer = f"{pct}%"

    # 6) Persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()