import argparse
from typing import List

from tools import (
    list_compensation_awards,
    get_unrecognized_compensation,
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _find_award_type(candidates: List[str], keyword: str) -> str:
    """Return the first award type from *candidates* that contains *keyword*.

    The search is performed case-insensitively.  Raises ``ValueError`` if there
    is no match – which would indicate a corrupt / unexpected database state.
    """

    keyword_low = keyword.lower()
    for c in candidates:
        if keyword_low in c.lower():
            return c
    raise ValueError(f"No award type containing '{keyword}' found among: {candidates}")


def compute_ratio(as_of_date: str = "2011-12-31") -> str:
    """Compute the ratio RSRS / RPSRS for *unrecognized* compensation expense.

    The amounts are retrieved through the public tool API (no direct DB access)
    to mimic the way an autonomous agent must work in this environment.
    """

    # 1) Discover which award types exist for the given date (first hop)
    awards = list_compensation_awards(as_of_date)

    # 2) Identify the relevant award identifiers
    rsrs_award   = _find_award_type(awards, "RSRS")
    rpsrs_award  = _find_award_type(awards, "RPSRS")

    # 3) Fetch the unrecognized compensation amounts (second hop)
    rsrs_amt  = get_unrecognized_compensation(as_of_date, rsrs_award)
    rpsrs_amt = get_unrecognized_compensation(as_of_date, rpsrs_award)

    if rsrs_amt is None or rpsrs_amt is None:
        raise RuntimeError("Required compensation amounts not found in the database")

    # 4) Calculate ratio and format with one decimal place, e.g. 1.9
    ratio = rsrs_amt / rpsrs_amt
    return f"{ratio:.1f}"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute the RSRS/RPSRS ratio for 2011-12-31 using tools")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    answer = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()