import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_segment_id,
    get_sales_millions,
    convert_to_usd,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1 – Resolve internal identifiers ---------------------------------
    fiscal_year = 2006
    fy_id = get_fiscal_year_id(fiscal_year)

    food_segment_name = "food and ingredients"
    total_segment_name = "total"

    food_seg_id = get_segment_id(food_segment_name)
    total_seg_id = get_segment_id(total_segment_name)

    # Step 2 – Fetch raw sales figures (could be in any currency) ------------
    food_amount, food_ccy = get_sales_millions(fy_id, food_seg_id)
    total_amount, total_ccy = get_sales_millions(fy_id, total_seg_id)

    # Step 3 – Convert amounts to USD so they are comparable -----------------
    food_usd = convert_to_usd(food_amount, food_ccy)
    total_usd = convert_to_usd(total_amount, total_ccy)

    # Step 4 – Compute percentage contribution ------------------------------
    answer = calculate_percentage(food_usd, total_usd)

    # Persist answer ---------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()