import argparse

# Import the abstractions ("tools") that were exposed for the agent.
from tools import (
    get_net_sales,
    calculate_percentage_change,
    pretty_format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in net sales between 2003 and 2004 using provided tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Fetch the required base figures via the database abstraction
    # ------------------------------------------------------------------
    net_sales_2003 = get_net_sales(2003)
    net_sales_2004 = get_net_sales(2004)

    # ------------------------------------------------------------------
    # Step-2: Compute the raw percentage change
    # ------------------------------------------------------------------
    pct_change_raw = calculate_percentage_change(net_sales_2003, net_sales_2004)

    # ------------------------------------------------------------------
    # Step-3: Convert the numeric result into the required presentation
    # format (whole-number percentage with a trailing "%" sign).
    # ------------------------------------------------------------------
    answer = pretty_format_percentage(pct_change_raw, decimals=0)

    # ------------------------------------------------------------------
    # Persist the answer so that the test harness can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()