import argparse
from tools import (
    get_index_value_for_year,
    calculate_percentage_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the growth rate of the S&P 500 index from 2011 to 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Retrieve index values for the two years of interest via the database-backed tool.
    start_value = get_index_value_for_year("S&P 500", 2011)
    end_value = get_index_value_for_year("S&P 500", 2016)

    # Step 2: Calculate percentage change between the two years.
    growth_rate = calculate_percentage_change(start_value, end_value)

    # Step 3: Format the result as a percentage string with one decimal.
    growth_rate_str = format_percentage(growth_rate, decimals=1)

    # Step 4: Persist the answer to the specified output path.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(growth_rate_str)


if __name__ == "__main__":
    main()