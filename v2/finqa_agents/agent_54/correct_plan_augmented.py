import argparse

# Import the *augmented* tool-kit (works on the richer DB)
from tools_augmented import (
    search_company_names,
    get_valuation_method_id,
    get_inventory_balance,
)

"""
correct_plan_augmented.py
=========================
Deterministic, non-LLM script that reproduces the ground-truth answer using the
public tools provided in *tools_augmented.py*.

High-level reasoning chain
--------------------------
1. Locate the company mentioned in the question.  We look it up by a keyword
   search ("Advance Auto") which yields the corresponding *company_id*.
2. Resolve the internal IDs of the valuation methods "FIFO" and "LIFO" via the
   dedicated helper.
3. Fetch the inventory balances for both valuation methods for fiscal-year
   2005.
4. Compute the percentage increase caused by reporting under LIFO instead of
   FIFO:  (LIFO − FIFO) / FIFO × 100.
5. Round to one decimal place because the narrative presents the figure that
   way ("5.6%").
6. Write the formatted answer string to the file specified via `--output`.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the company referenced in the natural-language question
    # ------------------------------------------------------------------
    # We search using a distinctive substring to obtain the numeric ID.
    candidate_ids = search_company_names("Advance Auto")
    if not candidate_ids:
        raise RuntimeError("Company 'Advance Auto Parts' not found in the DB")

    # There should be exactly one match; if multiple, we choose the first
    # because names are unique in the populated dataset.
    company_id = candidate_ids[0]

    # --------------------------------------------------------------
    # 2. Find method-IDs for FIFO and LIFO (these are stable labels)
    # --------------------------------------------------------------
    fifo_method_id = get_valuation_method_id("FIFO")
    lifo_method_id = get_valuation_method_id("LIFO")

    # ------------------------------
    # 3. Pull FY-2005 inventory data
    # ------------------------------
    year = 2005
    fifo_balance = get_inventory_balance(company_id, year, fifo_method_id)
    lifo_balance = get_inventory_balance(company_id, year, lifo_method_id)

    # -----------------------------------------------------------
    # 4. Compute percentage increase due to adoption of LIFO in 2005
    # -----------------------------------------------------------
    increase = lifo_balance - fifo_balance
    pct_increase = (increase / fifo_balance) * 100.0

    answer = f"{pct_increase:.1f}%"  # e.g., "5.6%"

    # -----------------------
    # 5. Persist the solution
    # -----------------------
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
