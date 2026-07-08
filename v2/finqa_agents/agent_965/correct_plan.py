import argparse
from tools import (
    get_plan_id_by_category,
    get_equity_plan_stats,
    compute_remaining_portion,
)

# ---------------------------------------------------------------------------
# CORRECT PLAN (non-augmented environment)
# ---------------------------------------------------------------------------
# The question we have to solve is:
#     "What portion of the securities approved by the security holders remains
#      available for future issuance?"
#
# Human reasoning chain (explicitly expressed here so it is transparent to the
# reader and easy to follow):
#   1. Identify the equity plan that is "approved by security holders".  We do
#      this by searching the `plan_categories` table for a category that
#      contains the phrase "approved by security holders" (case-insensitive).
#   2. Once we have the `plan_id`, look up its statistics (number issued &
#      number remaining) via the `equity_plan_stats` table.
#   3. Compute the portion of the total securities that are still available
#      (remaining / (issued + remaining)) and format it as a percentage with
#      one decimal place – exactly how the reference answer is expressed.
#
# Steps 1–3 are implemented with the three tools exposed in tools.py.  The
# present script simply orchestrates those tools in the right order.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the correct plan to answer the question")
    parser.add_argument("--output", required=True, help="Path to the file where the final answer will be written")
    args = parser.parse_args()

    # Step 1: locate the relevant plan (there should be exactly one)  
    plan_keyword = "approved by security holders"
    plan_id = get_plan_id_by_category(plan_keyword)
    if plan_id is None:
        raise RuntimeError(
            f"Could not locate an equity plan whose category includes '{plan_keyword}'."
        )

    # Step 2: fetch numeric statistics for that plan  
    stats = get_equity_plan_stats(plan_id)
    issued = stats["number_issued"]
    remaining = stats["number_remaining"]

    # Step 3: compute the required portion  
    answer = compute_remaining_portion(issued, remaining)

    # Persist result to the requested output path  
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
