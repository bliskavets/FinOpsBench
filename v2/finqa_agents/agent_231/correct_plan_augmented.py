import argparse

from tools_augmented import (
    get_product_id,
    get_metric_id,
    get_yearly_metric_value,
    calculate_percent_decrease,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PRODUCT_NAME = "Printing Papers and Graphic Arts Supplies and Equipment"
METRIC_NAME = "sales"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: Resolve human-readable names to internal numeric identifiers
    product_id = get_product_id(PRODUCT_NAME)
    metric_id = get_metric_id(METRIC_NAME)

    # Step 2: Retrieve the actual metric values for the two years of interest
    sales_2008 = get_yearly_metric_value(product_id, metric_id, 2008)
    sales_2009 = get_yearly_metric_value(product_id, metric_id, 2009)

    # Step 3: Compute the percentage decrease (rounded to nearest whole %)
    answer_str = calculate_percent_decrease(sales_2008, sales_2009)

    # Step 4: Persist result
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
