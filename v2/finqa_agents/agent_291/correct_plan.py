import argparse
from tools import get_segment_net_sales, get_top5_customer_sales_percentage


def compute_aggregate_net_sales(year: int) -> str:
    """Compute aggregate net sales for the given year rounded to the nearest whole million.

    Aggregate net sales = total segment net sales * (top-5-customer % / 100).
    """
    total_sales = get_segment_net_sales(year)  # in millions
    pct = get_top5_customer_sales_percentage(year)  # percentage number, e.g. 41.0
    aggregate_value = total_sales * pct / 100.0
    rounded = int(round(aggregate_value))
    return f"$ {rounded}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = compute_aggregate_net_sales(2008)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
