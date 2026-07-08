import argparse
from tools_augmented import (
    list_adjustment_categories,
    list_adjustments_in_category,
    get_adjustment_amount_by_year,
    sum_numbers,
)

# -----------------------------------------------------------------------------
# Constants that define the target data embedded in the natural-language question
# -----------------------------------------------------------------------------
TARGET_CATEGORY_NAME = "basel iii adjustments"  # lowercase for case-insensitive matching
TARGET_DESCRIPTIONS = {
    "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
    "add back of basel i deductions",
}
TARGET_YEAR = 2013  # The fiscal year implicitly referenced by the scenario


# -----------------------------------------------------------------------------
# Helper functions that encapsulate individual reasoning steps
# -----------------------------------------------------------------------------

def find_category_id(name: str) -> int:
    """Locate the *id* of the adjustment category whose name matches *name* (ci).

    Args:
        name: Category name to look for (case-insensitive).

    Returns:
        int: Primary-key id of the matching category.
    """
    categories = list_adjustment_categories()
    for cat in categories:
        if cat["name"].strip().lower() == name:
            return cat["id"]
    raise ValueError(f"Category not found: {name}")


def find_relevant_adjustment_ids(category_id: int):
    """Within *category_id*, return ids for the two target adjustment descriptions."""
    adjustments = list_adjustments_in_category(category_id)
    relevant_ids = [
        adj["id"]
        for adj in adjustments
        if adj["description"].strip().lower() in TARGET_DESCRIPTIONS
    ]
    if len(relevant_ids) != 2:
        raise ValueError(
            f"Expected 2 target adjustments but found {len(relevant_ids)}: {relevant_ids}"
        )
    return relevant_ids


def compute_decline():
    """Full pipeline: category -> adjustments -> amounts -> sum."""
    cat_id = find_category_id(TARGET_CATEGORY_NAME)
    adj_ids = find_relevant_adjustment_ids(cat_id)

    amounts = [
        get_adjustment_amount_by_year(adj_id, TARGET_YEAR) for adj_id in adj_ids
    ]
    decline = sum_numbers(amounts)
    return decline


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute Tier-1 capital decline absent Basel adjustments (augmented plan)."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    answer = compute_decline()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
