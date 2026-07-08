import argparse

from tools import get_metric_value, calculate_percentage_decrease


def main(output_path: str) -> None:
    """Derive the percentage decrease in net revenue from 2016 to 2017 using the
    database-backed helper tools and write the answer to *output_path*.
    """
    # Step 1: fetch the individual metric values (first hop)
    revenue_2016 = get_metric_value(2016, "net_revenue")
    revenue_2017 = get_metric_value(2017, "net_revenue")

    # Step 2: compute the percent change (second hop)
    percent_drop = calculate_percentage_decrease(revenue_2016, revenue_2017, decimals=1)

    # Step 3: format and output the result
    answer = f"{percent_drop}%"  # e.g., "2.7%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent decrease in net revenue (2016→2017).")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()
    main(args.output)
