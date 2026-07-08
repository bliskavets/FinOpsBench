import argparse
from tools import (
    fetch_segment_net_sales_mn,
    fetch_total_sales_mn,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage share of Food and Ingredients net sales in 2005.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve 2005 net sales for the Food and Ingredients segment
    food_ing_sales_2005 = fetch_segment_net_sales_mn("Food and Ingredients", 2005)

    # Step 2: retrieve the company's total 2005 net sales
    total_sales_2005 = fetch_total_sales_mn(2005)

    # Step 3: compute the percentage share
    answer = calculate_percentage(food_ing_sales_2005, total_sales_2005)

    # Persist the answer so the judging framework can read it
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()