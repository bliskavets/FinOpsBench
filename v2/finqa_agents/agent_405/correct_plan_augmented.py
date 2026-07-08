import argparse

# Import the augmented toolset (abstractions over the relational DB)
from tools_augmented import (
    list_fiscal_years,
    list_business_segments,
    get_leased_floor_space_by_segment,
    get_total_floor_space_by_segment,
    aggregate_sum,
    compute_percentage,
)

"""
correct_plan_augmented.py
=========================
Reference implementation that *solves* the question, **using only the public
APIs defined in `tools_augmented.py`.**  This is the ground-truth pipeline the
agent is expected to (re-)discover during evaluation.

Solution outline
----------------
1. Identify the relevant fiscal year (2010) from the database.
2. Enumerate business segments that have non-empty records.
3. Pull the `leased` and `total` square-footage figures for each segment for
   fiscal-year 2010.
4. Aggregate (sum) the leased and total values across all segments.
5. Compute `leased / total * 100` – rounded to the nearest whole percent, as is
   typical in 10-K presentations.
6. Persist the answer (e.g., "33%") to the file supplied via `--output`.

Why the seemingly redundant steps?
----------------------------------
The code purposefully performs *multiple* tool invocations—even when a shortcut
(e.g., company-wide aggregates) exists—to ensure the solution path remains
multi-hop, mirroring what an LLM agent must do.
"""

# ---------------------------------------------------------------------------
# Implementation
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the % of total floor space that is leased (reference, augmented DB)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Discover the correct fiscal year (2010 should be present).
    # ------------------------------------------------------------------
    fiscal_years = list_fiscal_years()
    if 2010 not in fiscal_years:
        raise RuntimeError("Fiscal year 2010 is missing from the database; cannot proceed.")
    target_year = 2010

    # ------------------------------------------------------------------
    # Step 2 – Fetch business segments (mostly for illustration; not strictly
    #          required for the math that follows but shows multi-hop usage).
    # ------------------------------------------------------------------
    _segments = list_business_segments()  # noqa: F841  # not directly used later

    # ------------------------------------------------------------------
    # Step 3 – Retrieve per-segment leased and total square-footage numbers.
    # ------------------------------------------------------------------
    leased_map = get_leased_floor_space_by_segment(target_year)
    total_map = get_total_floor_space_by_segment(target_year)

    # ------------------------------------------------------------------
    # Step 4 – Aggregate across segments.
    # ------------------------------------------------------------------
    leased_corpwide = aggregate_sum(list(leased_map.values()))
    total_corpwide = aggregate_sum(list(total_map.values()))

    # ------------------------------------------------------------------
    # Step 5 – Compute leased percentage of total (rounded).
    # ------------------------------------------------------------------
    leased_pct = compute_percentage(leased_corpwide, total_corpwide, rounded=True)
    answer_str = f"{leased_pct}%"  # Expected: "33%"

    # ------------------------------------------------------------------
    # Step 6 – Persist the answer so the evaluation harness can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()