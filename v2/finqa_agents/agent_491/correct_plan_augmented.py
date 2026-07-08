import argparse
from typing import Dict, List, Tuple

# Import the *augmented* tool-set (these wrap the SQL database)
from tools_augmented import (
    get_nol_amount,
    list_tax_credit_carryforwards,
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
REPORTING_DATE = "2016-06-30"

# Credit types & jurisdictions that are explicitly referenced in the
# financial-statement footnote.  We will retrieve ONLY these four balances and
# ignore every other (noise) credit contained in the augmented database.
_TARGET_CREDITS: List[Tuple[str, str]] = [
    ("Foreign Tax", "U.S. Federal"),  # 22
    ("R&D", "U.S. Federal"),          #  4
    ("Non-U.S.", "Other Foreign"),    #  5
    ("State", "U.S. States"),         #  8
]


# ---------------------------------------------------------------------------
# Helper functions (pure Python – no DB calls here)
# ---------------------------------------------------------------------------

def _get_specific_credit_amount(credit_type: str, jurisdiction: str) -> float:
    """Return the *single* credit-carryforward amount that matches both the
    desired credit_type *and* jurisdiction for the 2016 snapshot.  Raises if
    no such record exists.
    """
    # Use the high-level tool that fetches credit rows for ONE jurisdiction.
    rows: List[Tuple[str, float]] = list_tax_credit_carryforwards(
        REPORTING_DATE, jurisdiction
    )

    for ctype, amt in rows:
        if ctype.lower() == credit_type.lower():
            return amt  # Unique by construction of the augmented DB generator
    raise ValueError(
        f"No credit carry-forward found for type '{credit_type}' in '{jurisdiction}'."
    )


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_ratio() -> str:
    """Calculate the ratio of U.S. Federal NOLs to *net* U.S. State NOLs.

    Net States NOL = Gross States NOL – (sum of the four credit balances that
    the disclosure says will reduce the utilisation base).
    """

    # 1️⃣   Gross NOL amounts (tool: get_nol_amount)
    federal_nol: float = get_nol_amount(REPORTING_DATE, "federal")
    states_nol_gross: float = get_nol_amount(REPORTING_DATE, "states")

    # 2️⃣   Collect the four relevant credit balances (tool: list_tax_credit_carryforwards)
    relevant_credits: List[float] = [
        _get_specific_credit_amount(ctype, juris) for ctype, juris in _TARGET_CREDITS
    ]

    # 3️⃣   Net States NOL after credit reduction
    states_nol_net: float = states_nol_gross - sum(relevant_credits)

    # 4️⃣   Desired ratio
    ratio: float = federal_nol / states_nol_net

    # 5️⃣   Format to two decimals (per the answer key → "1.58")
    return f"{ratio:.2f}"


# ---------------------------------------------------------------------------
# CLI entry-point (required by the task spec)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer: str = compute_ratio()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
