import argparse
from tools_augmented import (
    get_category_of_label,
    get_amount_for_label_in_category,
    compute_percentage,
)


def main():
    """Derive the percentage of total maturities that were payable in 2011.

    The logic purposefully walks through multiple tool calls so that a potential
    agent has to discover the correct category for each label before it can
    retrieve the numerical amounts and perform the final calculation.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Determine the category under which the 2011 maturity lives.
    # ------------------------------------------------------------------
    cat_2011 = get_category_of_label("2011")
    if cat_2011 is None:
        raise ValueError("Unable to locate category for label '2011'.")

    # ------------------------------------------------------------------
    # Step 2: Determine the category for the aggregate total row. This
    #         intentionally forces another hop instead of hard-coding.
    # ------------------------------------------------------------------
    cat_total = get_category_of_label("total maturities")
    if cat_total is None:
        raise ValueError("Unable to locate category for label 'total maturities'.")

    # ------------------------------------------------------------------
    # Step 3: Fetch the numerical amounts using the categories discovered.
    # ------------------------------------------------------------------
    amount_2011 = get_amount_for_label_in_category("2011", cat_2011)
    total_maturities = get_amount_for_label_in_category("total maturities", cat_total)

    # ------------------------------------------------------------------
    # Step 4: Compute the percentage representation (rounded to 1 decimal).
    # ------------------------------------------------------------------
    answer = compute_percentage(amount_2011, total_maturities, decimals=1)

    # ------------------------------------------------------------------
    # Step 5: Persist answer to the output file.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
