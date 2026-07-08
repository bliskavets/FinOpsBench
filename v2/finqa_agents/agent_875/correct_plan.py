import argparse
from tools import (
    list_equity_plan_categories,
    retrieve_equity_plan_details,
    multiply_share_price,
    round_to_nearest_dollar,
)

"""
correct_plan.py (step 4)
~~~~~~~~~~~~~~~~~~~~~~~~
This script demonstrates – in plain Python – how an agent *could* chain the
published tools together to arrive at the correct numeric answer.

High-level recipe
-----------------
1. Discover which disclosure buckets are available (the helper is not strictly
   necessary because we already know that a pre-aggregated "total" row exists,
   but it exemplifies one exploratory step an LLM might perform).
2. Fetch the disclosure metrics for the "total" category.
3. Calculate gross proceeds: outstanding_shares × weighted_avg_price.
4. Round the result to the nearest whole dollar, mirroring common SEC practice.
5. Persist the final answer to the path supplied via --output.

No magic constants: every numeric value comes from the database through the
public tool layer.
"""

def compute_total_proceeds() -> int:
    # 1. Optional discovery step – list all categories and confirm that a
    #    pre-aggregated 'total' bucket is present.
    categories = list_equity_plan_categories()
    if "total" not in categories:
        raise RuntimeError("Database does not expose an aggregated 'total' row.")

    # 2. Pull the three disclosure columns for that total bucket.
    details = retrieve_equity_plan_details("total")
    outstanding_shares = details["outstanding_shares"]
    weighted_avg_price = details["weighted_avg_price"]

    # 3. Compute proceeds (shares × price).
    raw_proceeds = multiply_share_price(outstanding_shares, weighted_avg_price)

    # 4. Round to nearest dollar so formatting matches the expected answer.
    final_proceeds = round_to_nearest_dollar(raw_proceeds)
    return final_proceeds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_total_proceeds()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
