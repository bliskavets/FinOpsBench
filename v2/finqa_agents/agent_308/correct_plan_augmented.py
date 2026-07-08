import argparse
from tools_augmented import (
    list_categories,
    get_expense_id,
    get_total_expense_amount,
    get_component_amount,
)

"""
correct_plan_augmented.py
---------------------------------
Deterministic solution script that answers the question:
    "How much of the 2013 amortization expense is due to the term c-2 loan
    facility conversion?"

It relies *exclusively* on the public APIs provided by `tools_augmented.py`.
The calculation path purposefully contains several hops so that it mirrors the
kind of reasoning an autonomous agent must perform:
    1. Discover that the relevant expense category is named "amortization" by
       scanning the list of available categories.
    2. Resolve the `(year, category)` pair to an internal `expense_id`.
    3. Retrieve both (a) the expense total and (b) the slice attributable to
       the component that mentions "term c-2".
    4. Express the component as a percentage of the total, rounded to the
       nearest whole number, and format as a string with a trailing % sign.

The final answer is written to a path supplied via `--output`.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct expense category programmatically
    # ------------------------------------------------------------------
    categories = list_categories()  # e.g. ["amortization", "depreciation", ...]
    target_category = None
    for cat in categories:
        if cat.lower().startswith("amort"):
            target_category = cat  # we expect "amortization"
            break
    if target_category is None:
        raise RuntimeError("Could not locate the amortization category in DB")

    # ------------------------------------------------------------------
    # 2. Fetch the expense row for the fiscal year 2013 & that category
    # ------------------------------------------------------------------
    year = 2013
    expense_id = get_expense_id(year, target_category)

    # ------------------------------------------------------------------
    # 3. Pull the numbers needed for the ratio
    # ------------------------------------------------------------------
    total_amt = get_total_expense_amount(expense_id)  # expected 5.0 (millions)
    c2_amt = get_component_amount(expense_id, "term c-2")  # expected 1.0 (millions)

    if total_amt == 0:
        raise ZeroDivisionError("Total amortization amount is zero; cannot compute percentage.")

    pct = round((c2_amt / total_amt) * 100)  # -> 20
    answer = f"{pct}%"  # "20%"

    # ------------------------------------------------------------------
    # 4. Persist answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
