import argparse

from tools_augmented import (
    get_facility_category_id,
    get_metric_value,
    compute_ratio,
)

"""
correct_plan_augmented.py  (Step 7)
───────────────────────────────────────────────────────────────────────────────
Oracle solution that shows how the answer can be obtained by chaining the
high-level tools defined in tools_augmented.py .  No direct SQL queries or
hard-coded constants are used – everything is fetched through the public tool
APIs so that an agent could in principle follow exactly the same steps.

Target question (paraphrased):
    "What is the ratio of the warehouse space to the switching centers in
     square feet?"

The accepted benchmark answer is 2.6, which corresponds to:
    switching-center square footage ÷ warehouse square footage
        1 300 000 ÷ 500 000 = 2.6

Reasoning path encoded below:
    1. Translate the human-readable facility names ("switching centers",
       "warehouses") into internal category_id values via
       get_facility_category_id().
    2. For each category_id retrieve the `approximate_size_sqft` metric via
       get_metric_value().
    3. Compute the ratio using compute_ratio(), with switching space as the
       numerator and warehouse space as the denominator.
    4. Persist the formatted answer (single decimal) to the file passed in
       by --output.
"""


def solve() -> str:
    """Carry out the multi-hop reasoning chain and return the final answer."""
    # Step 1 – Resolve category IDs
    switching_cat_id = get_facility_category_id("switching centers")
    warehouse_cat_id = get_facility_category_id("warehouses")

    # Step 2 – Fetch square-footage metrics
    switching_sqft = get_metric_value(switching_cat_id, "approximate_size_sqft")
    warehouse_sqft = get_metric_value(warehouse_cat_id, "approximate_size_sqft")

    # Step 3 – Compute ratio (switching ÷ warehouse)
    ratio = compute_ratio(switching_sqft, warehouse_sqft)

    # Step 4 – Return as string with exactly one decimal place
    return f"{ratio:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Oracle solution for the augmented environment.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w") as f:
        f.write(answer)

    # Also print for convenience when running manually
    print(answer)


if __name__ == "__main__":
    main()