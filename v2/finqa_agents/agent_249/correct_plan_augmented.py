import sys
from typing import List

# Import core tools from the augmented toolset
from tools_augmented import (
    get_property_category_id,
    count_properties_by_category_id,
    sum_integers,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TARGET_CATEGORY_NAMES = [
    "triple-net",
    "seniors housing operating",
]

# ---------------------------------------------------------------------------
# Helper functions (internal)
# ---------------------------------------------------------------------------

def _get_target_category_ids() -> List[int]:
    """Resolve *category names* to their numeric primary keys.

    The augmented schema stores a numeric PK in `property_category.id` and
    uses it as a foreign-key reference from other tables.  Because the agent
    cannot know these IDs in advance, we first translate the human-readable
    names to IDs using the dedicated helper tool.
    """
    ids: List[int] = []
    for name in TARGET_CATEGORY_NAMES:
        cid = get_property_category_id(name)
        if cid is None:
            raise ValueError(f"Category name not found in DB: {name}")
        ids.append(cid)
    return ids


def _fetch_property_counts(category_ids: List[int]) -> List[int]:
    """Return the *number_of_properties* for each category_id in *category_ids*."""
    counts: List[int] = []
    for cid in category_ids:
        cnt = count_properties_by_category_id(cid)
        counts.append(cnt)
    return counts

# ---------------------------------------------------------------------------
# Main execution entry point
# ---------------------------------------------------------------------------

def main():
    # ---------------------------------------------------------------------
    # Parse CLI `--output <file>` argument (minimal, custom parsing)
    # ---------------------------------------------------------------------
    output_path = None
    for i, arg in enumerate(sys.argv):
        if arg == "--output" and i + 1 < len(sys.argv):
            output_path = sys.argv[i + 1]
            break
    if output_path is None:
        print("Usage: python correct_plan_augmented.py --output <file>")
        sys.exit(1)

    # 1. Identify the relevant category IDs
    category_ids = _get_target_category_ids()

    # 2. Count properties for each relevant category
    property_counts = _fetch_property_counts(category_ids)

    # 3. Sum the individual counts to obtain the answer
    total_properties = sum_integers(property_counts)

    # 4. Persist the answer to *output_path*
    with open(output_path, "w") as f:
        f.write(str(total_properties))


if __name__ == "__main__":
    main()
