import argparse

from tools import get_operating_profit, compute_growth_rate

SEGMENT = "MST"  # Mission Systems and Training business segment
CURRENT_YEAR = 2012
PREVIOUS_YEAR = 2011

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: obtain operating profit figures from the database via the provided tools
    profit_current = get_operating_profit(SEGMENT, CURRENT_YEAR)
    profit_previous = get_operating_profit(SEGMENT, PREVIOUS_YEAR)

    # Step 2: compute the year-over-year growth rate
    growth_rate_str = compute_growth_rate(profit_current, profit_previous)

    # Step 3: persist the answer
    with open(args.output, "w") as f:
        f.write(growth_rate_str)


if __name__ == "__main__":
    main()