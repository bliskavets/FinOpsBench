import argparse

from tools import (
    get_segment_net_sales,
    get_total_company_net_sales,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    fiscal_year = 2006
    segment = "food and ingredients"

    # Step 1: Retrieve segment‐level net sales for the given year.
    food_and_ing_sales = get_segment_net_sales(fiscal_year, segment)

    # Step 2: Retrieve company-wide total net sales for the same year.
    total_sales = get_total_company_net_sales(fiscal_year)

    # Step 3: Compute the percentage contribution of the segment to total sales.
    answer = calculate_percentage(food_and_ing_sales, total_sales)

    # Persist the answer for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()