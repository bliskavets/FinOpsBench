import argparse

# Import the augmented toolset
from tools_augmented import (
    get_product_names,
    list_ratings_for_product_year,
    is_rating_junk,
    get_exposure_percentage,
)

def main(output_path: str):
    """Determine the 2017 junk-rated share of derivative receivables.

    Deterministic multi-hop strategy (mirrors the reasoning an agent should do):
    1. Enumerate all products in the data set and pick the one that exactly
       matches "derivative_receivable" (case-insensitive comparison).
    2. For that product, obtain the list of rating buckets that are present for
       fiscal year 2017.
    3. For every rating bucket, call the `is_rating_junk` tool to decide whether
       it is classified as junk (< BBB-).
    4. For the junk buckets only, retrieve the exposure percentage via
       `get_exposure_percentage` and accumulate.
    5. Persist the resulting integer/float (converted to plain string) to the
       file designated by --output.
    """

    # ------------------------------------------------------------------
    # 1. Identify the relevant product name (derivative receivable)
    # ------------------------------------------------------------------
    product_name = None
    for p in get_product_names():
        if p.lower() == "derivative_receivable":
            product_name = p
            break

    if product_name is None:
        raise RuntimeError("Expected product 'derivative_receivable' not found in DB")

    # ------------------------------------------------------------------
    # 2. List all rating labels linked to that product & year 2017
    # ------------------------------------------------------------------
    rating_labels_2017 = list_ratings_for_product_year(product_name, 2017)

    # ------------------------------------------------------------------
    # 3–4. Filter junk ratings and aggregate their exposure percentages
    # ------------------------------------------------------------------
    total_pct = 0.0
    for rating in rating_labels_2017:
        if is_rating_junk(rating):
            pct = get_exposure_percentage(product_name, rating, 2017)
            total_pct += pct

    # The synthetic data uses whole-number percentages, but casting to int keeps
    # us robust in case of future float values such as 18.0.
    answer_str = str(int(round(total_pct)))

    # ------------------------------------------------------------------
    # 5. Write answer to disk
    # ------------------------------------------------------------------
    with open(output_path, "w") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()
    main(args.output)
