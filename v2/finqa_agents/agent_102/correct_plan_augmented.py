"""correct_plan_augmented.py

Reference solution for the *augmented* environment.  The script uses only the
public tools defined in ``tools_augmented.py`` – the very same interface an LLM
agent will have access to – in order to calculate the percentage increase in
Citigroup's operating-lease obligations from 2009 to 2010.

Reasoning chain (all explicit, one tool per logical hop):

1. Resolve the internal *year_id* values for calendar years 2009 and 2010 by
   calling ``fetch_fiscal_year_id``.
2. Resolve the internal *category_id* for the category name
   "operating lease obligations" via ``fetch_obligation_category_id``.
3. Retrieve the obligation amounts (in millions USD) for the two (year_id,
   category_id) pairs with ``fetch_obligation_amount``.
4. Derive the percentage increase using ``compute_percentage_increase``.
5. Format the numeric result to one decimal place and append a percent sign so
   it matches the verbal answer format (e.g. "10.6%").
6. Persist the answer to the path provided through the ``--output`` CLI
   argument so that the evaluation harness can pick it up.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    fetch_fiscal_year_id,
    fetch_obligation_category_id,
    fetch_obligation_amount,
    compute_percentage_increase,
)

###############################################################################
# Main solver                                                                 #
###############################################################################

def main(output_path: str) -> str:
    """Execute the reference reasoning chain and store the final answer."""

    # ------------------------------------------------------------------
    # Step 1: Map calendar years to their primary-key identifiers.
    # ------------------------------------------------------------------
    year_id_2009 = fetch_fiscal_year_id(2009)
    year_id_2010 = fetch_fiscal_year_id(2010)

    # ------------------------------------------------------------------
    # Step 2: Obtain the category identifier for operating-lease obligations.
    # ------------------------------------------------------------------
    op_lease_cat_id = fetch_obligation_category_id("operating lease obligations")

    # ------------------------------------------------------------------
    # Step 3: Retrieve the raw obligation figures (in millions USD).
    # ------------------------------------------------------------------
    amount_2009 = fetch_obligation_amount(year_id_2009, op_lease_cat_id)
    amount_2010 = fetch_obligation_amount(year_id_2010, op_lease_cat_id)

    # ------------------------------------------------------------------
    # Step 4: Compute and format the percentage increase.
    # ------------------------------------------------------------------
    pct_increase = compute_percentage_increase(amount_2009, amount_2010)
    answer_str = f"{pct_increase:.1f}%"  # round to one decimal place

    # ------------------------------------------------------------------
    # Step 5: Persist the answer so that the tests can validate it.
    # ------------------------------------------------------------------
    Path(output_path).write_text(answer_str, encoding="utf-8")

    return answer_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the percentage increase in operating lease obligations (augmented DB)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer will be written.",
    )
    args = parser.parse_args()

    main(args.output)
