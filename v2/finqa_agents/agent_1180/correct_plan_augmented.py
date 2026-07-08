import argparse
import math

from tools_augmented import (
    list_all_commitment_categories,
    get_commitment_amount,
    get_grand_total_commitments,
)

"""
correct_plan_augmented.py
=========================
Reference implementation that *must* be able to run end-to-end using only the
publicly exposed helpers from `tools_augmented.py`.

Reasoning path (multi-hop)
-------------------------
1. Discover **all** contractual-commitment categories by calling
   `list_all_commitment_categories()`.
2. For each category, individually fetch the amount booked in the fiscal-year
   bucket "2017" via `get_commitment_amount(category, "2017")` and accumulate
   the sum.  This reconstructs the total 2017 obligation without using the
   shortcut helper `get_yearly_total`, deliberately lengthening the chain.
3. Retrieve the already-computed grand total of commitments across *all* years
   through `get_grand_total_commitments()`.
4. Compute the proportion of 2017 commitments relative to the grand total and
   express it as a whole-number percentage, rounded *down* (flooring) to match
   the convention in the source disclosure.
5. Write the answer (e.g. "8%") into the file path supplied via `--output`.
"""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2 – reconstruct the 2017 total from per-category amounts
    # ------------------------------------------------------------------
    categories = list_all_commitment_categories()
    total_2017 = 0.0
    for cat in categories:
        amt = get_commitment_amount(cat, "2017")  # returns 0.0 if not applicable
        total_2017 += amt

    # ------------------------------------------------------------------
    # Step 3 – fetch the grand total across *all* years / categories
    # ------------------------------------------------------------------
    grand_total = get_grand_total_commitments()

    # ------------------------------------------------------------------
    # Step 4 – percentage calculation (floor to nearest integer)
    # ------------------------------------------------------------------
    raw_percent = (total_2017 / grand_total) * 100.0
    percent_whole = math.floor(raw_percent + 1e-12)  # guard tiny FP error
    answer = f"{percent_whole}%"

    # ------------------------------------------------------------------
    # Step 5 – persist result
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
