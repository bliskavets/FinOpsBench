import argparse

# Import the richer tool-set defined for the augmented environment
from tools_augmented import (
    get_year_id,
    get_category_id,
    get_hedge_value_millions,
    sum_numbers,
    percentage,
)


def main(output_path: str):
    """Compute the percentage share of CVA–related hedges in 2013.

    The computation intentionally follows a multi-hop path that mirrors how an
    autonomous agent would have to chain the provided tools:

    1. Translate the human-readable year and category names into internal DB IDs
       (two separate look-ups).
    2. Retrieve the numeric hedge values using the IDs.
    3. Combine the two values to obtain the total for the year.
    4. Express the CVA portion as a percentage of that total.
    """

    # --- Hop 1: obtain internal identifiers ---------------------------------
    year_2013_id = get_year_id(2013)
    loans_cat_id = get_category_id("hedges of loans and lending-related commitments")
    cva_cat_id = get_category_id("cva and hedges of cva")

    # --- Hop 2: fetch the hedge values (in millions) -------------------------
    hedges_loans_value = get_hedge_value_millions(year_2013_id, loans_cat_id)
    cva_hedges_value = get_hedge_value_millions(year_2013_id, cva_cat_id)

    # --- Hop 3: compute totals ----------------------------------------------
    total_hedges_value = sum_numbers([hedges_loans_value, cva_hedges_value])

    # --- Hop 4: percentage calculation --------------------------------------
    pct_cva_of_total = percentage(cva_hedges_value, total_hedges_value)  # absolute=True by default

    # Round to nearest whole percent and format as requested
    answer = f"{int(round(pct_cva_of_total))}%"

    # Persist the answer so the evaluator can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools to solve the hedges percentage task.")
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    main(args.output)