import argparse
from typing import List, Optional

# Import the FULL augmented tool-set (the only gateway to the DB)
from tools_augmented import (
    list_all_commitment_type_names,
    resolve_commitment_type_id,
    list_all_year_bucket_labels,
    resolve_year_bucket_id,
    fetch_commitment_amount_by_ids,
)

###############################################################################
# Helper logic                                                              #
###############################################################################

def locate_commitment_type(target_substr: str) -> str:
    """Return the *actual* commitment-type label whose text contains
    *target_substr* (case-insensitive).  Raises if no unique match is found.
    The function purposely goes through the discovery tool instead of relying
    on any hard-coded label so that the plan mirrors how an agent should work.
    """
    names: List[str] = list_all_commitment_type_names()

    matches = [n for n in names if target_substr.lower() in n.lower()]
    if len(matches) == 0:
        raise RuntimeError(f"No commitment type contains substring '{target_substr}'.")
    if len(matches) > 1:
        raise RuntimeError(
            f"Substring '{target_substr}' is ambiguous; matched: {matches}."
        )
    return matches[0]  # The single, unambiguous match


def obtain_amount(commitment_type: str, bucket_label: str) -> float:
    """Fetch the numeric amount for (commitment_type, bucket_label).

    Uses the low-level ID-based route to emphasise the multi-hop journey:
       1. commitment-type name  –> commitment_type_id
       2. year-bucket   label  –> year_bucket_id
       3. IDs pair –> monetary amount
    """
    c_id: Optional[int] = resolve_commitment_type_id(commitment_type)
    if c_id is None:
        raise RuntimeError(f"Unknown commitment-type '{commitment_type}'.")

    y_id: Optional[int] = resolve_year_bucket_id(bucket_label)
    if y_id is None:
        raise RuntimeError(f"Unknown year-bucket label '{bucket_label}'.")

    amount: Optional[float] = fetch_commitment_amount_by_ids(c_id, y_id)
    if amount is None:
        raise RuntimeError(
            f"No monetary figure for commitment_type='{commitment_type}', bucket='{bucket_label}'."
        )
    return amount


def compute_percentage(numerator: float, denominator: float) -> str:
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute percentage.")
    pct_int = round((numerator / denominator) * 100)
    return f"{pct_int}%"

###############################################################################
# Main                                                                       #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the file to write the answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct commitment-type label that refers to
    #    "operating leases".  We do not hard-code the exact case/spacing
    #    but rely on run-time discovery for robustness.
    # ------------------------------------------------------------------
    commitment_type_label: str = locate_commitment_type("operating leases")

    # ------------------------------------------------------------------
    # 2. Discover year-bucket labels just to mimic a full exploration.
    #    We *expect* to find both "thereafter" and "total" amongst them.
    # ------------------------------------------------------------------
    available_buckets: List[str] = list_all_year_bucket_labels()
    for required in ("thereafter", "total"):
        if required not in [lb.lower() for lb in available_buckets]:
            raise RuntimeError(f"Required bucket '{required}' not present in DB!")

    # ------------------------------------------------------------------
    # 3. Retrieve the two numeric figures via the multi-hop route.
    # ------------------------------------------------------------------
    amt_thereafter: float = obtain_amount(commitment_type_label, "thereafter")
    amt_total: float       = obtain_amount(commitment_type_label, "total")

    # ------------------------------------------------------------------
    # 4. Compute the percentage and persist the answer.
    # ------------------------------------------------------------------
    answer: str = compute_percentage(amt_thereafter, amt_total)

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()