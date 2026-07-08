import argparse
from tools import (
    get_glass_segment_net_sales,
    get_glass_segment_operating_income,
    compute_return_on_sales,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive operating-income return on sales (ROS) for the discontinued glass segment in 2017 by orchestrating the available tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1: Pull the raw facts for 2017 via the DB-backed tools.
    # ---------------------------------------------------------------------
    target_year = 2017
    net_sales_2017 = get_glass_segment_net_sales(target_year)  # → 217 (millions)
    op_income_2017 = get_glass_segment_operating_income(target_year)  # → 30 (millions)

    # ---------------------------------------------------------------------
    # Step-2: Convert those facts into the desired metric using the pure
    #         computational helper tool.
    # ---------------------------------------------------------------------
    ros_2017 = compute_return_on_sales(op_income_2017, net_sales_2017, precision=1)  # "13.8%"

    # ---------------------------------------------------------------------
    # Step-3: Persist the final answer exactly as a string (e.g., "13.8%").
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(ros_2017)


if __name__ == "__main__":
    main()
