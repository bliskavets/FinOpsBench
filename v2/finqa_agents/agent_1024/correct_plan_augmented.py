#!/usr/bin/env python3
"""
correct_plan_augmented.py

Reference implementation that solves the task *using the augmented tool
set* defined in `tools_augmented.py`.  The logic here demonstrates a path
that an LLM-driven agent could realistically discover with multi-step
tool usage.

Steps followed:
1. Discover that the relevant expense category is "Rent Expense" and the
   expense type is "SG&A" (hard-coded here, but an agent could first call
   `list_expense_categories()` / `list_expense_types()`).
2. Resolve those human-readable names to their internal surrogate keys
   via `get_category_id()` and `get_type_id()`.
3. Fetch the numeric figures (in millions USD) for fiscal years 2014 and
   2015 using `get_expense_amount_million()`.
4. Feed the two numbers into `calculate_percentage_change()` to obtain a
   formatted percentage string, rounded to whole numbers (e.g. "41%").
5. Write the answer to the path provided by `--output` so that the
   grading harness can compare it with the agent’s answer.

The script assumes that the augmented synthetic database
(`synthetic_finance.db`) has already been generated (via
`synthetic_db_generator_augmented.py`).
"""
from __future__ import annotations

import argparse
from pathlib import Path

# Import only the public tool functions (exactly what an agent would see)
from tools_augmented import (
    list_expense_categories,
    list_expense_types,
    get_category_id,
    get_type_id,
    get_expense_amount_million,
    calculate_percentage_change,
)


# ---------------------------------------------------------------------------
# Reference solution using the augmented tools
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the % change in SG&A rent expense from 2014 to 2015 using the augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer string (e.g. '41%').")
    args = parser.parse_args()

    # Step 1 – Identify the category and type names we care about.
    # (Here they are known; an agent might call the *list_* tools first.)
    target_category_name = "Rent Expense"
    target_type_name = "SG&A"

    # Optional sanity check that the names exist in the DB
    assert target_category_name in list_expense_categories(), "Category name not found in DB."
    assert target_type_name in list_expense_types(), "Expense type name not found in DB."

    # Step 2 – Resolve names → internal IDs
    cat_id = get_category_id(target_category_name)
    type_id = get_type_id(target_type_name)

    # Step 3 – Pull the monetary values (millions USD)
    rent_2014 = get_expense_amount_million(cat_id, type_id, 2014)
    rent_2015 = get_expense_amount_million(cat_id, type_id, 2015)

    # Step 4 – Compute the percentage change (rounded to 0 decimals as per disclosure)
    answer = calculate_percentage_change(rent_2014, rent_2015)

    # Step 5 – Persist answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
