import argparse
from typing import List, Optional

# Import ONLY the public tools that are exposed to the agent in the augmented
# environment.  Using these abstractions ensures the same multi-hop reasoning
# path an LLM agent must follow.
from tools_augmented import (
    get_company_id_by_name,
    find_facility_ids,
    list_tranche_ids,
    get_tranche_commitment_millions,
    get_letter_of_credit_utilisation_millions,
)


# ---------------------------------------------------------------------------
# Helper logic (pure Python – no direct DB queries)
# ---------------------------------------------------------------------------

def _aggregate_commitment(tranche_ids: List[int]) -> float:
    """Return the sum of commitments for *tranche_ids* (in millions)."""
    total = 0.0
    for tid in tranche_ids:
        commit = get_tranche_commitment_millions(tid)
        if commit is None:
            # Defensive: skip tranches that unexpectedly disappear
            continue
        total += commit
    return total


def _aggregate_loc_utilised(tranche_ids: List[int], utilisation_date: str) -> float:
    """Return aggregate letter-of-credit utilisation across *tranche_ids* on
    *utilisation_date* (ISO YYYY-MM-DD)."""
    utilised = 0.0
    for tid in tranche_ids:
        utilised += get_letter_of_credit_utilisation_millions(tid, utilisation_date)
    return utilised


def compute_percentage(company: str, facility_keyword: str, utilisation_date: str) -> Optional[str]:
    """High-level routine that stitches together the individual tool calls
    required to obtain the utilisation percentage.  Returns the formatted
    answer like "3.1%" or None if the data cannot be retrieved."""

    # Step 1 – resolve the company id
    company_id = get_company_id_by_name(company)
    if company_id is None:
        return None

    # Step 2 – locate the facility (one or more ids may match)
    facility_ids = find_facility_ids(company_id, facility_keyword)
    if not facility_ids:
        return None

    # In this scenario only one facility should match.  Pick the first one to
    # keep the logic simple while remaining tolerant to duplicates.
    facility_id = facility_ids[0]

    # Step 3 – retrieve all tranche ids for that facility (the augmented DB
    # splits facilities into tranches)
    tranche_ids = list_tranche_ids(facility_id)
    if not tranche_ids:
        return None

    # Step 4 – compute totals
    commitment_total = _aggregate_commitment(tranche_ids)
    utilised_total = _aggregate_loc_utilised(tranche_ids, utilisation_date)

    if commitment_total == 0:
        return None

    percentage = round((utilised_total / commitment_total) * 100, 1)
    return f"{percentage}%"


# ---------------------------------------------------------------------------
# CLI entry point – mirrors earlier correct_plan.py but relies on the
# augmented tool chain.
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage of the August 2021 credit facility that was drawn as LCs on 2016-12-31 (augmented version).")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    answer = compute_percentage(
        company="Entergy Texas",
        facility_keyword="august 2021",  # uniquely identifies the facility
        utilisation_date="2016-12-31",
    )

    if answer is None:
        raise RuntimeError("Failed to compute the utilisation percentage – required data is missing.")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
