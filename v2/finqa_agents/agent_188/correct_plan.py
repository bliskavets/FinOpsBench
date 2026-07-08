import argparse

from tools import (
    fetch_revenue_for_year,
    calculate_percentage_change,
    format_as_percentage,
)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in revenue from 2009 to 2010")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the necessary revenue figures via tools
    revenue_2010 = fetch_revenue_for_year(2010)
    revenue_2009 = fetch_revenue_for_year(2009)

    # Step 2: Calculate the percentage change using the provided helper tool
    pct_change = calculate_percentage_change(revenue_2010, revenue_2009)

    # Step 3: Format the result for human-readable output
    answer = format_as_percentage(pct_change)

    # Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
