import argparse
from typing import List, Tuple

# Import augmented tools exposing DB abstractions
from tools_augmented import (
    list_asset_categories,
    get_amortisation_years,
    get_amortisation_expense,
    search_credit_facilities,
    get_facility_limits,
    convert_to_millions,
    get_latest_limit_before,
)

# -----------------------------------------------------------------------------
# Helper functions (internal to the plan)
# -----------------------------------------------------------------------------

CATEGORY_KEYWORDS = ["finite", "management", "contracts"]
FACILITY_KEYWORDS = ["unsecured", "revolving", "credit"]


def _pick_category(candidates: List[Tuple[int, str]]) -> int:
    """Return the category_id that best matches finite-lived management contracts."""
    # Heuristic: choose the first whose name contains *all* keywords
    for cid, name in candidates:
        lower_name = name.lower()
        if all(k in lower_name for k in CATEGORY_KEYWORDS):
            return cid
    # Fallback to first candidate if nothing matches perfectly (defensive)
    if not candidates:
        raise ValueError("No finite-lived categories were found in the DB.")
    return candidates[0][0]


def _pick_facility(candidates: List[Tuple[int, str]]) -> int:
    """Select the unsecured revolving credit facility from search results."""
    for fid, name in candidates:
        lower = name.lower()
        if all(k in lower for k in FACILITY_KEYWORDS):
            return fid
    if not candidates:
        raise ValueError("No facilities matched the search keyword.")
    return candidates[0][0]


# -----------------------------------------------------------------------------
# Main procedure assembling the multi-hop reasoning chain
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the relevant finite-lived intangible-asset category
    # ------------------------------------------------------------------
    finite_categories = list_asset_categories(finite_life_only=True)  # List[(id, name)]
    category_id = _pick_category(finite_categories)

    # ------------------------------------------------------------------
    # 2. Fetch the 2010 amortisation expense for that category
    # ------------------------------------------------------------------
    amort_2010 = get_amortisation_expense(category_id, 2010)  # already in millions

    # ------------------------------------------------------------------
    # 3. Locate the unsecured revolving credit facility
    # ------------------------------------------------------------------
    revolving_candidates = search_credit_facilities("revolving")
    facility_id = _pick_facility(revolving_candidates)

    # ------------------------------------------------------------------
    # 4. Obtain the facility limit that was effective prior to 2010
    #     (matching the situation described in the narrative)
    # ------------------------------------------------------------------
    facility_limit_mn = get_latest_limit_before(facility_id, "2010-01-01")

    # ------------------------------------------------------------------
    # 5. Calculate percentage
    # ------------------------------------------------------------------
    percentage = (amort_2010 / facility_limit_mn) * 100.0
    answer = f"{percentage:.1f}%"  # format with one decimal place

    # ------------------------------------------------------------------
    # 6. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()