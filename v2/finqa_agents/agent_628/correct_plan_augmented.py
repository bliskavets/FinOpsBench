import argparse

from tools_augmented import (
    get_financial_statement_id,
    get_line_item_amount,
    compute_percentage_change,
)

"""
correct_plan_augmented.py
--------------------------------
Ground-truth reference implementation that solves the task **using only the
augmented tool-set**.

Logical steps followed (mirrors how an agent is expected to reason):

1. Locate the unique Cash-Flow Statement IDs for the years 2007 and 2006 via
   `get_financial_statement_id`.
2. For each statement-ID, pull the numeric figure for the line-item
   "cash flows from operating activities" using `get_line_item_amount`.
3. Feed both numbers to `compute_percentage_change` to obtain the final answer
   string (rounded to one decimal place and suffixed with "%").
4. Persist the answer to the file indicated by `--output` so the evaluation
   harness can compare it to the agent’s response.

No direct SQL access or hard-coded constants are used—everything goes through
public tools.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reference solution that uses augmented tools to compute the percentage change in operating cash flow from 2006 to 2007.",
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------
    # Step 1: Obtain statement IDs for each year.
    # ---------------------------------------------------------------
    stmt_2007 = get_financial_statement_id(2007)  # hop 1
    stmt_2006 = get_financial_statement_id(2006)

    # ---------------------------------------------------------------
    # Step 2: From each statement, pull the required line-item amount.
    # ---------------------------------------------------------------
    ocf_2007 = get_line_item_amount(stmt_2007, "cash flows from operating activities")  # hop 2
    ocf_2006 = get_line_item_amount(stmt_2006, "cash flows from operating activities")

    # ---------------------------------------------------------------
    # Step 3: Compute percentage change.
    # ---------------------------------------------------------------
    answer = compute_percentage_change(ocf_2007, ocf_2006)

    # ---------------------------------------------------------------
    # Step 4: Persist the answer.
    # ---------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
