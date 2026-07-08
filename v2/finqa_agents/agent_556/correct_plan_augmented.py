import argparse
from tools_augmented import (
    list_facilities_by_classification,
    get_total_square_footage,
)

"""
correct_plan_augmented.py
=========================
This script shows the *reference* multi-step reasoning path that reaches the
answer –  the total square footage of **leased** distribution-related property –
inside the *augmented* environment.

Because the richer schema distinguishes between several facility
classifications (distribution, mixing, office, …) and keeps property units in
a separate table, the agent must:

1. Discover every facility whose classification is either "distribution" or
   "mixing" (office premises are irrelevant).  Two separate tool calls are
   used for that purpose.
2. For each such facility ask for the **leased** square footage only (ignoring
   owned units) and aggregate the results.
3. Output the final total as a plain integer string.

The resulting chain therefore requires *at least* three tool interactions and
cannot be shortcut by a single direct query.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1: gather facilities that belong to the relevant classifications
    # ------------------------------------------------------------------
    distribution_sites = list_facilities_by_classification("distribution")
    mixing_sites = list_facilities_by_classification("mixing")

    # Combine & deduplicate while preserving deterministic order
    relevant_sites = sorted(set(distribution_sites + mixing_sites))

    # ------------------------------------------------------------------
    # STEP 2: accumulate leased square footage for each relevant facility
    # ------------------------------------------------------------------
    total_leased_sqft = 0
    for site in relevant_sites:
        leased_sqft = get_total_square_footage(site, ownership_filter="leased")
        total_leased_sqft += leased_sqft

    # ------------------------------------------------------------------
    # STEP 3: persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(total_leased_sqft))


if __name__ == "__main__":
    main()
