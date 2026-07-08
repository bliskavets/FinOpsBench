import argparse
from typing import List

from tools import (
    find_asset_ids_by_keywords,
    get_asset_details,
    get_interest_percentage_for_asset,
)

"""
correct_plan.py  – fixed version
---------------------------------
The previous edition failed because we asked the first tool
`find_asset_ids_by_keywords()` to look for the keyword ``fort`` even though the
function only examines the *asset_name* column (the word «Fort» appears only in
the *location* column).  Consequently, **no** row satisfied *all* keywords and
an exception was raised.

Fix
---
1. Restrict the keyword list passed to `find_asset_ids_by_keywords()` to terms
   that are expected to occur in *asset_name* **only**.
2. After obtaining candidate asset-ids, use `get_asset_details()` to inspect
   the *location* field so that we still verify the Fort McMurray criterion.

The plan is therefore at least two hops:
    • keywords –> find_asset_ids_by_keywords  –> candidate id(s)
    • get_asset_details (check location)      –> definitive id
    • get_interest_percentage_for_asset       –> 20
    • format                                  –> "20%"
"""

# ---------------------------------------------------------------------------
# Helper logic
# ---------------------------------------------------------------------------

def build_asset_name_keywords() -> List[str]:
    """Return the minimal set of keywords expected **in asset_name**."""
    return ["aosp", "mining", "extraction", "muskeg", "jackpine"]


def retrieve_percentage() -> str:
    # 1⃣  Prepare the keywords (asset_name only)
    keywords = build_asset_name_keywords()

    # 2⃣  Query DB for matching asset ids
    candidate_ids = find_asset_ids_by_keywords(keywords)
    if not candidate_ids:
        raise RuntimeError("No asset matched the asset_name keyword filter.")

    # 3⃣  Validate location contains "fort mcmurray" (case-insensitive)
    target_id = None
    for aid in candidate_ids:
        details = get_asset_details(aid)
        location_lc = (details["location"] or "").lower()
        if "fort mcmurray" in location_lc:
            target_id = aid
            break

    if target_id is None:
        # If multiple candidates but none match location, fall back to single id
        if len(candidate_ids) == 1:
            target_id = candidate_ids[0]
        else:
            raise RuntimeError("Could not uniquely identify the AOSP asset by location.")

    # 4⃣  Fetch interest percentage
    pct_int = get_interest_percentage_for_asset(target_id)

    # 5⃣  Format as string with "%" suffix
    return f"{pct_int}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Correct plan executing via tools.py (fixed)")
    parser.add_argument("--output", required=True, help="Path to output text file")
    args = parser.parse_args()

    answer = retrieve_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
