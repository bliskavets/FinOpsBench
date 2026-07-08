"""correct_plan_augmented.py
-------------------------------------------------
Compute: What percentage of total revenue was Bayer Healthcare in 2009?
Relies exclusively on the higher-fidelity abstractions declared in
`tools_augmented.py`, which wrap the augmented SQLite schema.

Execution plan
==============
1. Resolve partner id for "bayer healthcare" via `get_partner_id`.
2. Fetch that partner’s collaboration revenue for FY-2009 using
   `get_partner_revenue_by_category_and_year(partner_id, "collaboration", 2009)`.
3. Retrieve company-wide total revenue for 2009 with
   `get_company_total_revenue`.
4. Compute percentage = (partner_rev / total_rev) * 100, round to nearest
   whole number, append "%".
5. Write the resulting string into the file given by `--output`.

No hidden constants are hard-coded other than the textual names that appear
in the schema (partner name & category).  All numeric values are looked up
at run-time through the provided tools.
"""
from __future__ import annotations

import argparse
from typing import Optional

from tools_augmented import (
    get_partner_id,
    get_partner_revenue_by_category_and_year,
    get_company_total_revenue,
)

###############################################################################
# Core logic                                                                  #
###############################################################################

def compute_bayer_pct_2009() -> Optional[str]:
    """Return Bayer Healthcare’s share of 2009 total revenue as a string.

    Returns
    -------
    str | None
        Percentage formatted like "18%" if data available; otherwise None.
    """

    # 1. Resolve partner id (first hop)
    partner_name = "bayer healthcare"
    partner_id = get_partner_id(partner_name)
    if partner_id is None:
        return None

    # 2. Collaboration revenue for that partner in 2009 (second hop)
    bayer_rev = get_partner_revenue_by_category_and_year(
        partner_id=partner_id,
        category_name="collaboration",
        fiscal_year=2009,
    )
    if bayer_rev is None:
        return None

    # 3. Total company revenue for 2009 (third hop)
    total_rev = get_company_total_revenue(2009)
    if total_rev is None or total_rev == 0:
        return None

    # 4. Compute and format percentage
    pct = round((bayer_rev / total_rev) * 100)
    return f"{pct}%"

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute Bayer % of revenue (2009)")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_bayer_pct_2009()
    if answer is None:
        raise ValueError("Could not compute the requested percentage – missing data.")

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
