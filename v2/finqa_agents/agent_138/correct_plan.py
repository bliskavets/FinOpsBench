import argparse

from tools import get_metric_for_year, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Derive growth rate of Space Systems net sales from 2014 to 2015 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written")
    args = parser.parse_args()

    # --- Step 1 : fetch underlying facts from the database through the dedicated tool
    net_sales_2014 = get_metric_for_year(2014, "net_sales")
    net_sales_2015 = get_metric_for_year(2015, "net_sales")

    # --- Step 2 : transform raw facts into the requested figure (percentage change)
    growth_rate = calculate_percentage_change(net_sales_2014, net_sales_2015, precision=1)

    # --- Step 3 : output the final answer
    with open(args.output, "w") as f:
        f.write(growth_rate)


if __name__ == "__main__":
    main()