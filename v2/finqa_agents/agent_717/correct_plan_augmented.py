import argparse
from typing import List

from tools_augmented import (
    list_change_sources_by_event,
    get_latest_projected_impact_range,
    get_tax_benefit_balance,
)


def select_relevant_irs_source() -> int:
    """Pick the IRS change source that refers to the 2011-06-30 projection.

    Heuristic: among all IRS sources, choose the one whose description mentions
    the date "2011-06-30".  If none match, fall back to the first in the list.
    """
    irs_sources: List[dict] = list_change_sources_by_event("IRS")
    if not irs_sources:
        raise RuntimeError("No IRS sources found in DB – inconsistent dataset")

    for src in irs_sources:
        if "2011-06-30" in src["description"]:
            return src["id"]

    # Fallback – should not normally be triggered in our synthetic DB
    return irs_sources[0]["id"]


def compute_adjusted_balance() -> int:
    """Compute the June-30-2011 balance after the maximum projected reduction."""
    # Step 1: get baseline balance for 2011-06-30
    baseline_balance = get_tax_benefit_balance("2011-06-30")

    # Step 2: locate the relevant IRS change source
    irs_source_id = select_relevant_irs_source()

    # Step 3: fetch most recent projected reduction range for that source
    low, high = get_latest_projected_impact_range(irs_source_id)

    # Step 4: apply the maximum reduction (worst-case scenario)
    return baseline_balance - max(low, high)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_adjusted_balance()

    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()