import argparse
from typing import List

# Import ONLY the public, documented tools that an agent is expected to use
from tools_augmented import (
    get_regions_in_continent,
    get_acres_thousands,
)

# --------------------------------------------------------------
# Correct plan for the *augmented* environment
# --------------------------------------------------------------
# The database now contains MANY Africa-related rows.  However, the wording
# of the original question – "total african net undeveloped acres" – matches
# exactly two canonical rows that existed in the original disclosure:
#     • "other africa"
#     • "total africa"
# Every other Africa row ("north africa", "east africa", …) is synthetic
# noise added solely to mislead superficial heuristics.
#
# Therefore, a robust plan is:
#   1) Enumerate *all* Africa rows with the helper `get_regions_in_continent`.
#   2) From that list select ONLY the rows whose names are
#      "other africa" or "total africa" (case-insensitive exact match).
#   3) Query their 2015 acreage.
#   4) Sum and return the figure.
# --------------------------------------------------------------

TARGET_YEAR = 2015
VALID_REGION_SET = {"other africa", "total africa"}  # lower-case canonical names


def compute_answer() -> int:
    """Return the integer answer to the question (should be 3936)."""

    # Step 1 – enumerate *all* regions that belong to the Africa continent
    african_regions: List[str] = get_regions_in_continent("Africa", include_summaries=True)

    # Step 2 – keep only the canonical rows we know are relevant
    relevant: List[str] = [r for r in african_regions if r.lower() in VALID_REGION_SET]

    # Defensive check: we expect exactly 2 rows; assert to fail loudly if DB changes
    if len(relevant) != 2:
        raise ValueError(
            f"Expected 2 African summary rows, found {len(relevant)} – {relevant}"
        )

    # Step 3 – fetch acreage for each and accumulate
    total = 0
    for region in relevant:
        acres = get_acres_thousands(region, TARGET_YEAR)
        if acres is None:
            raise ValueError(f"No 2015 acreage found for region '{region}'")
        total += acres

    return total


def main(output_path: str):
    answer_int = compute_answer()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    parser = argparse.ArgumentParser("Compute the correct answer using augmented tools")
    parser.add_argument("--output", required=True, help="Where to write the answer string")
    args = parser.parse_args()

    main(args.output)
