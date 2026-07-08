import argparse
from tools_augmented import (
    get_segment_id,
    get_financial_value,
    get_customer_sales_percentage,
)


SEGMENT_NAME = "Home and Networks Mobility"
CUSTOMER_GROUP = "Top5"
TARGET_YEAR = 2008


def compute_aggregate_net_sales() -> str:
    """Compute the aggregate net sales for TARGET_YEAR.

    Steps (multi-hop):
    1. Translate the human segment name into its internal `segment_id`.
    2. Retrieve the total net-sales figure (millions) for that segment & year.
    3. Retrieve the percentage of sales attributable to the specified customer group.
    4. Multiply, divide by 100, round to nearest million and format.
    """
    # Hop 1 – identify the correct segment row inside the DB
    segment_id = get_segment_id(SEGMENT_NAME)

    # Hop 2 – fetch raw financial metric
    total_net_sales = get_financial_value(segment_id, TARGET_YEAR, "net_sales_million")

    # Hop 3 – fetch concentration percentage
    pct_top5 = get_customer_sales_percentage(segment_id, TARGET_YEAR, CUSTOMER_GROUP)

    # Final arithmetic reasoning (performed outside the DB)
    aggregate_value = total_net_sales * pct_top5 / 100.0
    rounded_value = int(round(aggregate_value))

    return f"$ {rounded_value}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    answer = compute_aggregate_net_sales()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
