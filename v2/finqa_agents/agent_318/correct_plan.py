import argparse
from typing import List, Optional

from tools import (
    list_year_buckets_for_commitment,
    get_amount_for_commitment_year,
)


# ---------------------------------------------------------------------------
# Helper functions (domain-level logic, no DB access directly: use tools)
# ---------------------------------------------------------------------------

def fetch_required_buckets(commitment_type: str) -> List[str]:
    """Return the list of available buckets for *commitment_type*.

    This leverages the discovery-style tool so that the calling code does not
    need any hard-coded knowledge about the schema.
    """
    return list_year_buckets_for_commitment(commitment_type)


def obtain_amount(commitment_type: str, bucket: str) -> float:
    """Wrapper around *get_amount_for_commitment_year* that asserts presence."""
    amt: Optional[float] = get_amount_for_commitment_year(commitment_type, bucket)
    if amt is None:
        raise ValueError(
            f"No amount recorded for commitment_type='{commitment_type}', bucket='{bucket}'."
        )
    return amt


def compute_percentage(after_2019: float, total: float) -> str:
    """Return a human-readable percentage string rounded to nearest integer."""
    if total == 0:
        raise ZeroDivisionError("Total amount is zero; cannot compute percentage.")
    pct = round((after_2019 / total) * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    commitment_type = "operating leases"

    # 1. Discover which temporal buckets are stored for operating leases.
    buckets = fetch_required_buckets(commitment_type)

    # 2. We specifically need the value for the bucket named "thereafter" (i.e., after 2019)
    #    as well as the overall "total" bucket.
    required_buckets = {"thereafter", "total"}
    missing = required_buckets.difference(buckets)
    if missing:
        raise RuntimeError(f"Database is missing expected buckets: {sorted(missing)}")

    thereafter_amt = obtain_amount(commitment_type, "thereafter")
    total_amt = obtain_amount(commitment_type, "total")

    answer = compute_percentage(thereafter_amt, total_amt)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
