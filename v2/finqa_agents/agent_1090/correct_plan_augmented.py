import argparse

from tools_augmented import (
    get_product_category_id,
    get_region_id,
    get_global_metric_millions,
    get_regional_sales_billion,
    convert_billions_to_millions,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan for the *augmented* environment:
#   1. Resolve surrogate keys (IDs) for the business dimensions involved.
#   2. Retrieve the global product-level 2014 sales (millions USD).
#   3. Retrieve the North-American 2014 sales for the same product (billions).
#   4. Convert the regional figure to millions.
#   5. Compute the percentage that the regional figure represents of the
#      global one.
#   6. Output the percentage followed by the "%" symbol.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – dimension resolution
    prod_cat_id = get_product_category_id("Printing Papers")
    region_id = get_region_id("North America")

    # Step 2 – global 2014 sales (millions)
    global_sales_2014_mn = get_global_metric_millions(prod_cat_id, 2014, "sales")

    # Step 3 – regional 2014 sales (billions)
    na_sales_2014_bn = get_regional_sales_billion(region_id, prod_cat_id, 2014)

    # Step 4 – convert to millions
    na_sales_2014_mn = convert_billions_to_millions(na_sales_2014_bn)

    # Step 5 – percentage computation
    pct = calculate_percentage(na_sales_2014_mn, global_sales_2014_mn)

    # Step 6 – output
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(f"{pct}%")


if __name__ == "__main__":
    main()