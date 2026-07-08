import argparse
from pathlib import Path

# Import the augmented-tool layer (built for the richer DB schema)
from tools_augmented import (
    list_all_expense_categories,
    find_category_id,
    get_severance_expense_amount,
    compute_percentage,
)


def _resolve_required_category_ids() -> tuple[int, int]:
    """Return the (incremental_id, total_id) needed for the computation.

    The logic deliberately executes **two hops**:
        1. List *all* categories (exploratory/distractor capability).
        2. Resolve the exact IDs we care about via `find_category_id`.
    """
    # Hop A – discover what categories exist (distractor step but useful).
    _ = list_all_expense_categories()  # the return value is not strictly used

    # Hop B – resolve the concrete IDs that will be required next.
    incr_id = find_category_id("incremental_severance")
    total_id = find_category_id("total_severance")
    return incr_id, total_id


def main(output_path: str) -> None:
    """Compute the percent of incremental severance expense for 2009.

    Execution path (multi-hop):
        1. Resolve category IDs (uses two tool calls).
        2. Fetch the 2009 expense amounts for both categories.
        3. Convert to a percentage with one-decimal precision.
    """
    YEAR = 2009

    # ------------------------------------------------------------------
    # Hop 1 – category lookup
    # ------------------------------------------------------------------
    incr_cat_id, total_cat_id = _resolve_required_category_ids()

    # ------------------------------------------------------------------
    # Hop 2 – fetch numeric amounts for 2009
    # ------------------------------------------------------------------
    incr_amount = get_severance_expense_amount(YEAR, incr_cat_id)
    total_amount = get_severance_expense_amount(YEAR, total_cat_id)

    # ------------------------------------------------------------------
    # Hop 3 – convert ratio to human-readable percentage
    # ------------------------------------------------------------------
    answer = compute_percentage(incr_amount, total_amount, decimals=1)

    # Persist answer so that the test harness can pick it up.
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()
    main(args.output)
