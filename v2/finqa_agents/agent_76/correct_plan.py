import argparse
from pathlib import Path

# Import the tools the agent is supposed to use
from tools import (
    fetch_total_recurring_capex,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # Step 1 – obtain the totals for the two years of interest
    total_2006 = fetch_total_recurring_capex(2006)
    total_2007 = fetch_total_recurring_capex(2007)

    # Step 2 – compute the percent change using the dedicated helper
    percent_change = calculate_percentage_change(total_2006, total_2007)

    # Step 3 – persist the answer
    Path(args.output).write_text(percent_change)


if __name__ == "__main__":
    main()