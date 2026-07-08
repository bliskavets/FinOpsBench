import argparse
from typing import List, Tuple, Optional

# Augmented-toolkit imports --------------------------------------------------
from tools_augmented import (
    search_facility_by_alias,
    get_facility_commitment_musd,
    get_letters_of_credit_musd,
    get_loans_outstanding_musd,
    add_numbers,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Constants derived from the narrative of the SEC filing (but *not* the table)
# ---------------------------------------------------------------------------

ALIAS_FRAGMENT: str = "variable interest entity credit facility"  # robust identifier
AS_OF_DATE: str = "2017-12-31"  # reporting date asked in the question


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def locate_target_facility() -> int:
    """Return the *facility_id* that corresponds to the VIE credit facility.

    The narrative calls it the “system energy nuclear fuel company variable
    interest entity credit facility”.  We rely on the *alias* mapping created
    in the augmented database to go from that fragment → facility id.
    """
    facilities: List[Tuple[int, str]] = search_facility_by_alias(ALIAS_FRAGMENT)
    if not facilities:
        raise RuntimeError("No facility matched the expected alias fragment")

    # In the synthetic dataset the first (and only) match is the correct one.
    facility_id, _facility_name = facilities[0]
    return facility_id


def compute_utilisation_percentage() -> str:
    """End-to-end calculation of utilisation, expressed as a percentage string."""
    # 1. Resolve the credit-facility identifier.
    facility_id: int = locate_target_facility()

    # 2. Pull commitment (denominator) and utilisation components (numerator parts).
    commitment_musd: float = get_facility_commitment_musd(facility_id)
    loc_musd: float = get_letters_of_credit_musd(facility_id, AS_OF_DATE)
    loans_musd: float = get_loans_outstanding_musd(facility_id, AS_OF_DATE)

    # 3. Aggregate the numerator via a *separate* maths helper (encouraging multi-hop).
    total_drawn_musd: float = add_numbers([loc_musd, loans_musd])

    # 4. Convert to percentage with one decimal place.
    utilisation_pct: str = compute_percentage(total_drawn_musd, commitment_musd, decimals=1)
    return utilisation_pct


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Correct solution using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer: str = compute_utilisation_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
