import argparse
from pathlib import Path

# Import the higher-level helper functions ("tools") that wrap the augmented DB
from tools_augmented import (
    list_reinsurance_agreements,
    get_agreement_perils,
    get_agreement_total_coverage_thousand,
)

"""
correct_plan_augmented.py
=========================
Derives the solution for the question:

    "In 2014 what was the total amount of catastrophe reinsurance coverage the
    company obtained (in thousands)?"

Rationale behind the canonical answer (450 000):
------------------------------------------------
According to the narrative, on 24-Apr-2014 the company entered into two
collateralised reinsurance contracts that provide catastrophe coverage for
*named storm* events (and in one case also earthquakes) with limits of
250 000 k and 200 000 k respectively.  A subsequent November-2014 contract
covers only earthquakes; it is not counted toward the requested total, hence
250 000 k + 200 000 k = 450 000 k.

In the *augmented* synthetic database the information is fragmented:
  • reinsurance_agreements  – basic contract metadata
  • agreement_perils        – which perils each contract covers
  • coverage_layers         – one-or-many monetary layers per contract

The plan reproduced here requires several tool calls (≥3 hops):
    1. Retrieve *all* 2014 collateralised agreements          → tool#1
    2. For each agreement inspect its peril list              → tool#2
       Keep only those that include the peril "named storm".
    3. For the remaining agreements fetch their *total*       → tool#3
       coverage (summing layers internally).
    4. Sum the two resulting numbers → final answer.
"""


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_total_2014_catastrophe_coverage() -> int:
    """Return the integer 450000 given the augmented DB state."""

    # Step-1: list agreements for calendar year 2014 that are collateralised
    agreements_2014 = list_reinsurance_agreements(year=2014, collateralized=True)

    # Step-2: filter by peril "named storm"
    target_ids = []
    for ag in agreements_2014:
        perils = [p.lower() for p in get_agreement_perils(ag["id"])]
        if "named storm" in perils:
            target_ids.append(ag["id"])

    # Step-3: obtain coverage for each selected agreement
    total = 0
    for ag_id in target_ids:
        total += get_agreement_total_coverage_thousand(ag_id)

    return total


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_total_2014_catastrophe_coverage()

    # Persist as plain string for downstream evaluation
    Path(args.output).write_text(str(answer), encoding="utf-8")


if __name__ == "__main__":
    main()
