#!/usr/bin/env python3
"""
correct_plan_augmented.py

Derives the answer to the question:
    "What was the net notional amounts of purchases and sales under SFAS 140 in
    2003 (US$ billions)?"

This script ONLY relies on the high-level helpers exposed by
``tools_augmented.py`` – it never queries the SQLite database directly.

Logical steps
-------------
1. Discover which *category code* corresponds to purchases under SFAS 140.
2. Discover which *category code* corresponds to sales under SFAS 140.
3. Retrieve each notional amount for the year 2003 via the codes obtained.
4. Compute the net value = purchases − sales.
5. Persist the answer (as an **integer** string) to the file given by
   ``--output``.

Why multiple hops?
------------------
The augmented tool layer requires mapping a human description (e.g. "purchase")
to an abstract category *code* before a notional amount can be fetched.  The
script purposefully follows that path so the evaluation harness can verify that
an agent would need to chain tools in the same manner.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    get_category_code_by_keyword,
    get_notional_by_year_and_code,
)

YEAR = 2003  # year of interest for the question


def _lookup_notional(year: int, keyword: str) -> float:
    """Helper that translates *keyword* → category code → notional amount."""
    code = get_category_code_by_keyword(keyword)
    if code is None:
        raise RuntimeError(f"No category found whose description contains '{keyword}'.")

    notional = get_notional_by_year_and_code(year, code)
    if notional is None:
        raise RuntimeError(
            f"No notional entry for year {year} and category code '{code}'."
        )
    return notional


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1-2: obtain notionals for purchases and sales via indirection
    # ------------------------------------------------------------------
    purchases = _lookup_notional(YEAR, "purchase")
    sales = _lookup_notional(YEAR, "sale")

    # ------------------------------------------------------------------
    # Step 3: compute net amount
    # ------------------------------------------------------------------
    net = purchases - sales  # already in billions

    # ------------------------------------------------------------------
    # Step 4: output as a plain string (integer expected: 7)
    # ------------------------------------------------------------------
    Path(args.output).write_text(str(int(net)))


if __name__ == "__main__":
    main()
