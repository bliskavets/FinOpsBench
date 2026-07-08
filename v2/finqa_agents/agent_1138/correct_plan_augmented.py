import argparse

"""correct_plan_augmented.py
---------------------------------------------------------------------
Derives the answer to the financial-reporting question using ONLY the
helper functions exposed in *tools_augmented.py* (multi-hop version).

Target question
===============
    In 2013, WITHOUT the reclassification to litigation reserve, what
    would the ending balance of the mortgage repurchase liability be
    (expressed in millions of USD)?

Accounting logic
----------------
A typical liability roll-forward already incorporates every line item
shown above it.  Therefore the reported ending balance *includes* the
impact of the reclassification.  To obtain a hypothetical ending balance
that **excludes** that entry we simply reverse it:

    adjusted_ending = reported_ending − reclassification_amount

Sign convention: the figures are stored exactly as they appeared in the
10-K – negatives reduce the liability.  Subtracting the (negative)
reclassification therefore *adds back* its absolute value, which is what
we want.

Multi-hop retrieval path implemented here
-----------------------------------------
1. Resolve the internal numeric ID for each relevant line-item *code*
   using `get_line_item_id`.
2. Use that ID plus the fiscal year to fetch the amount from
   `yearly_amounts` via `get_amount_by_year_and_id`.
3. Apply the simple arithmetic adjustment.
"""

from tools_augmented import (
    get_line_item_id,
    get_amount_by_year_and_id,
)

# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def compute_adjusted_ending_balance(year: int = 2013) -> int:
    """Return the hypothetical ending balance in millions (int)."""

    # 1. Map public codes to internal IDs.
    rl_end_id = get_line_item_id("RL_END")
    rl_reclass_id = get_line_item_id("RL_RECLASS")

    # 2. Retrieve the actual amounts for the requested fiscal year.
    rl_end_amt = get_amount_by_year_and_id(year, rl_end_id)
    rl_reclass_amt = get_amount_by_year_and_id(year, rl_reclass_id)

    # 3. Remove the impact of the reclassification.
    adjusted_amt = rl_end_amt - rl_reclass_amt
    return adjusted_amt


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be stored"
    )
    args = parser.parse_args()

    answer_int = compute_adjusted_ending_balance()
    answer_str = str(answer_int)  # environment expects a string

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
