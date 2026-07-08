import argparse

from tools_augmented import (
    get_category_id,
    get_total_amount_for_category_id,
    compute_percentage_part_of_total,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of total contractual obligations related to long-term debt using the augmented toolset."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the answer will be written",
    )
    args = parser.parse_args()

    # --- Step 1: resolve category IDs ---------------------------------------
    long_term_debt_id = get_category_id("long-term debt")
    grand_total_id = get_category_id("total")

    # --- Step 2: fetch the total amounts for those categories --------------
    long_term_debt_amount = get_total_amount_for_category_id(long_term_debt_id)
    grand_total_amount = get_total_amount_for_category_id(grand_total_id)

    # --- Step 3: compute the percentage share ------------------------------
    answer = compute_percentage_part_of_total(long_term_debt_amount, grand_total_amount)

    # --- Step 4: persist the result ----------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
