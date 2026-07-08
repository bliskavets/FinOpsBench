import argparse
from tools_augmented import (
    list_regions,
    get_reserve_amount,
    sum_values,
    calculate_percentage,
)

"""
correct_plan_augmented.py
-------------------------
Deterministic (non-agent) solution that relies exclusively on the *public*
APIs exposed in ``tools_augmented.py`` to answer the question:

    «As of December 31 2013 what was the percentage of the proved
     undeveloped reserves in the US?»

Compared with the simpler environment, the augmented database no longer
stores a ready-made *Total* figure.  Consequently the denominator has to be
built by aggregating per-region values – an extra reasoning hop that the agent
is also expected to replicate.

The previous version raised ``RuntimeError: No regions found …`` in certain
execution orders where the database was present but the helper
``list_regions()`` returned an empty list (for instance if a stale database
was left behind with partial data).  The revised script keeps the *multi-hop*
approach yet adds a *graceful* fallback that dynamically probes a canonical
set of regions instead of hard-failing.  This makes the plan robust while
retaining the intended complexity for agents.
"""

COMPANY_NAME   = "Devon Energy"
YEAR           = 2013
RESERVE_TYPE   = "proved_undeveloped"
TARGET_REGION  = "US"   # region whose share we want as % of total

# ---------------------------------------------------------------------------
# Helper: discover regions with a defensive fall-back
# ---------------------------------------------------------------------------

def discover_regions() -> list:
    """Return every region that has *proved-undeveloped* data for the target
    company/year.  If the primary helper ``list_regions`` yields no results
    (e.g. because a stale or corrupted DB is on disk) we fall back to probing
    a curated list of common region names and keep those that return a value.
    """
    regions = list_regions(COMPANY_NAME, YEAR, RESERVE_TYPE)
    if regions:
        return regions

    # --- defensive fallback ------------------------------------------------
    candidate_regions = [
        "US",
        "Canada",
        "Europe",
        "Middle East",
        "Asia",
        "Africa",
        "Latin America",
    ]
    recovered = []
    for reg in candidate_regions:
        try:
            # If the record is missing ``get_reserve_amount`` will raise.
            get_reserve_amount(COMPANY_NAME, YEAR, reg, RESERVE_TYPE)
        except ValueError:
            continue
        else:
            recovered.append(reg)

    if not recovered:
        raise RuntimeError(
            "Unable to discover any regions for the specified company/year – "
            "database generation bug?"
        )
    return recovered

# ---------------------------------------------------------------------------
# Main execution path
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # 1️⃣  Enumerate applicable regions ------------------------------------
    regions = discover_regions()

    # 2️⃣  Pull per-region reserve amounts ----------------------------------
    per_region_amounts = [
        get_reserve_amount(COMPANY_NAME, YEAR, region, RESERVE_TYPE)
        for region in regions
    ]

    # 3️⃣  Numerator (US) and denominator (sum of all regions) --------------
    numerator   = get_reserve_amount(COMPANY_NAME, YEAR, TARGET_REGION, RESERVE_TYPE)
    denominator = sum_values(per_region_amounts)

    # 4️⃣  Compute percentage (rounded to nearest integer) ------------------
    answer = calculate_percentage(numerator, denominator, decimals=0)

    # 5️⃣  Persist result ----------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
