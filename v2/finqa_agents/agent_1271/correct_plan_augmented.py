import argparse
import sys
from tools_augmented import (
    search_instruments,
    list_years_for_instrument,
    get_gross_contractual_amount,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
=========================
Deterministic script – **no LLMs involved** – that follows the *same path* an
ideal agent could take when operating with the augmented toolset.  The logic is
kept deliberately explicit so that every major helper exposed in
`tools_augmented.py` is exercised at least once.

High-level algorithm
--------------------
1. Discover the canonical name of the financial instrument using the fuzzy
   `search_instruments` tool.
2. Confirm the years for which the *gross contractual amount* metric exists via
   `list_years_for_instrument` (defensive step, mimics exploration).
3. Pull the amounts for 2008 & 2009 using `get_gross_contractual_amount`.
4. Compute the percentage change with `compute_percentage_change`.
"""


def resolve_instrument() -> str:
    """Use fuzzy search to locate the canonical instrument name."""
    # The question talks about "standby letters of credit"; to mimic partial
    # knowledge we intentionally search for a substring only.
    candidates = search_instruments("letters of credit")
    if not candidates:
        raise RuntimeError("Failed to locate instrument via search_instruments().")

    # We expect exactly one canonical match: "standby letters of credit".
    for c in candidates:
        if "standby" in c.lower():
            return c
    # Fallback – just pick first if heuristic above failed
    return candidates[0]


def fetch_required_amounts(instr: str):
    """Retrieve (amount_2008, amount_2009) in millions."""
    years_available = list_years_for_instrument(instr)
    if 2008 not in years_available or 2009 not in years_available:
        raise RuntimeError("Required years not present in DB for instrument: " + instr)

    amt_2008 = get_gross_contractual_amount(instr, 2008, unit="millions")
    amt_2009 = get_gross_contractual_amount(instr, 2009, unit="millions")
    if amt_2008 is None or amt_2009 is None:
        raise RuntimeError("Failed to fetch amounts for required years.")
    return amt_2008, amt_2009


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – instrument discovery
    instrument = resolve_instrument()

    # Step 2 – data retrieval
    amt_2008, amt_2009 = fetch_required_amounts(instrument)

    # Step 3 – compute percentage change (from 2008 to 2009)
    pct_change = compute_percentage_change(amt_2008, amt_2009, decimals=1)

    # Persist answer
    with open(args.output, "w") as f:
        f.write(pct_change)


if __name__ == "__main__":
    main()
