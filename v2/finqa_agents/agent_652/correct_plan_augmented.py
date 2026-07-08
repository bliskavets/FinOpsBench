import argparse

# Step 7 – correct_plan_augmented.py
# ----------------------------------
# This script demonstrates how a *well-behaved* agent could chain the
# higher-granularity tools exposed in tools_augmented.py to answer the
# question:
#     "What is the change in weighted average shares outstanding for diluted
#      net earnings per share between 2005 and 2006, in millions?"
#
# Required logical hops (mirrors intended agent path):
#   1. Convert the human-readable year (e.g. 2005) into the internal
#      primary-key *year_id*.
#   2. Convert the metric name "diluted" into its *metric_type_id*.
#   3. Look up the metric value (share count) via the composite key
#      (year_id, metric_type_id).
#   4. Repeat for the second year.
#   5. Compute the arithmetic change (end – start).
#
# No table literals or hard-coded answers are used – every datum is fetched via
# the public tools.

from tools_augmented import (
    year_to_internal_id,
    metric_name_to_id,
    get_share_metric_by_ids,
    compute_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Reference implementation that solves the diluted-shares question using augmented tools."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Translate human years → internal keys
    # ------------------------------------------------------------------
    year_id_2005 = year_to_internal_id(2005)
    year_id_2006 = year_to_internal_id(2006)

    # ------------------------------------------------------------------
    # 2. Translate metric name → internal key
    # ------------------------------------------------------------------
    diluted_metric_id = metric_name_to_id("diluted")

    # ------------------------------------------------------------------
    # 3. Retrieve the diluted share counts for the two years
    # ------------------------------------------------------------------
    diluted_2005 = get_share_metric_by_ids(year_id_2005, diluted_metric_id)
    diluted_2006 = get_share_metric_by_ids(year_id_2006, diluted_metric_id)

    # ------------------------------------------------------------------
    # 4. Compute the change (millions)
    # ------------------------------------------------------------------
    change_millions = compute_change(diluted_2005, diluted_2006)

    # Expected output format: simple string (e.g. "-4.4")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_millions))


if __name__ == "__main__":
    main()
