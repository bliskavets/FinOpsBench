import argparse
from typing import List

from tools_augmented import (
    find_asset_ids_by_name_keywords,
    filter_asset_ids_by_region,
    get_company_interest_percentage,
)

"""
correct_plan_augmented.py
=========================
Solves the task – *What is our percentage of our interest in the AOSP 2019s
mining and extraction assets located near Fort McMurray, including the Muskeg
River and the Jackpine mines?* – by composing the **augmented** toolset.

High-level plan (multi-hop)
---------------------------
1. Identify candidate `asset_id` values via *asset-name* keywords.
2. Narrow the list to those whose geographic region contains the phrase
   "Fort McMurray".
3. Query the ownership stake that "Our Corporation" holds in the remaining
   asset (should be unique).
4. Format the integer percentage with a trailing "%" and output the answer.
"""

COMPANY_NAME = "Our Corporation"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def build_asset_keywords() -> List[str]:
    """Return keywords expected to appear in *asset_name*."""
    return ["aosp", "mining", "extraction", "muskeg", "jackpine"]


def retrieve_interest_percentage() -> str:
    # 1⃣  Locate candidate assets by name
    keywords = build_asset_keywords()
    candidate_ids = find_asset_ids_by_name_keywords(keywords)
    if not candidate_ids:
        raise RuntimeError("No assets matched the name-keyword filter.")

    # 2⃣  Refine by geographic region (Fort McMurray)
    filtered_ids = filter_asset_ids_by_region(candidate_ids, "fort mcmurray")
    if not filtered_ids:
        # Fallback: if none mention Fort McMurray, keep original list
        filtered_ids = candidate_ids

    # Ideally a single target id remains; otherwise choose the first that
    # gives a valid ownership record for Our Corporation.
    target_id = None
    for aid in filtered_ids:
        pct = get_company_interest_percentage(aid, COMPANY_NAME)
        if pct is not None:
            target_id = aid
            interest_pct = pct
            break

    if target_id is None:
        raise RuntimeError("Could not determine an asset owned by Our Corporation from the candidates.")

    # 3⃣  Format answer
    return f"{interest_pct}%"

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Execute the correct augmented plan and write the answer.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    answer = retrieve_interest_percentage()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
