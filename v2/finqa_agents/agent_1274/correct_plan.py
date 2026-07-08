import argparse
from tools import (
    get_net_cash_from_operations,
    get_cash_flow_non_gaap,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage of net cash from operations retained as cash flow for 2013 using available tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Fetch raw figures for 2013 using the database-wrapper tools
    # ------------------------------------------------------------------
    year_of_interest = 2013
    net_cash_ops = get_net_cash_from_operations(year_of_interest)
    cash_flow = get_cash_flow_non_gaap(year_of_interest)

    # Defensive check: ensure the data exist
    if net_cash_ops is None or cash_flow is None:
        raise ValueError(
            f"Missing financial data for {year_of_interest}. Cannot compute percentage."
        )

    # ------------------------------------------------------------------
    # Step 2 – Transform numbers into the requested metric (percentage)
    # ------------------------------------------------------------------
    percent_retained = calculate_percentage(cash_flow, net_cash_ops, precision=2)

    # ------------------------------------------------------------------
    # Step 3 – Persist the final answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percent_retained)


if __name__ == "__main__":
    main()
