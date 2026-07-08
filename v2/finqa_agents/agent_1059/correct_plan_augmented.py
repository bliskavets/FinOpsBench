import argparse
from typing import List, Dict

# Import augmented toolset
from tools_augmented import (
    search_property_types,
    list_available_years,
    list_available_metrics,
    get_metric_value,
)

"""
correct_plan_augmented.py
-------------------------
Derives the answer to

    "What percent of total NOI is from outpatient medical?"

using ONLY the abstractions defined in tools_augmented.py.
The solution purposefully chains several tools so that the path is
non-trivial (multi-hop), yet deterministic.

High-level algorithm
1. Discover every property-type whose name includes the word "outpatient".
2. From those, isolate the U.S. "outpatient medical" entry because the
   question is about the consolidated U.S. portfolio (as in the scenario
   description).
3. Inspect which fiscal years are available for that property-type; we are
   interested in the year 2017 (the one referenced in the scenario).
4. Verify that the metric "pct_total_noi" exists for 2017; this guards
   against situations where the DB schema changes.
5. Retrieve the numeric value of that metric and format it with a trailing
   "%" sign so that it exactly matches the expected canonical answer.
"""

TARGET_YEAR = 2017
TARGET_METRIC = "pct_total_noi"
TARGET_PT_NAME = "outpatient medical"
TARGET_REGION = "US"


def select_us_outpatient_medical(records: List[Dict]) -> Dict:
    """Given a list of property-type dicts returned by `search_property_types`,
    pick the one whose (name, region) exactly matches the U.S. outpatient
    medical category.  Raises ValueError if not found.
    """
    for rec in records:
        if (
            rec["name"].strip().lower() == TARGET_PT_NAME
            and rec["region"].strip().upper() == TARGET_REGION
        ):
            return rec
    raise ValueError("Could not find the U.S. outpatient medical record amongst candidates.")


def find_valid_year(years: List[int]) -> int:
    """Return TARGET_YEAR if present in `years`; otherwise raise."""
    if TARGET_YEAR in years:
        return TARGET_YEAR
    raise ValueError(f"Expected year {TARGET_YEAR} not available in financial records.")


def ensure_metric_available(metrics: List[str]) -> None:
    if TARGET_METRIC not in metrics:
        raise ValueError(f"Metric '{TARGET_METRIC}' not found for the given record.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # Step 1: discover property types that mention "outpatient"
    outpatient_candidates = search_property_types("outpatient")

    # Step 2: isolate U.S. outpatient medical
    outpatient_us = select_us_outpatient_medical(outpatient_candidates)
    pt_id = outpatient_us["id"]

    # Step 3: list available fiscal years and pick 2017
    years = list_available_years(pt_id)
    year = find_valid_year(years)

    # Step 4: double-check the metric exists
    metrics = list_available_metrics(pt_id, year)
    ensure_metric_available(metrics)

    # Step 5: fetch metric value and format
    pct_value = get_metric_value(pt_id, year, TARGET_METRIC)
    answer = f"{pct_value}%"  # retain original precision; DB stores 17.2 exactly

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also echo to stdout for convenience during local runs
    print(answer)


if __name__ == "__main__":
    main()
