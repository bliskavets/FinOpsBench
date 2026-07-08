import argparse

# Import tools from the augmented toolbox
from tools_augmented import (
    get_segment_identifier,
    get_annual_operating_profit_by_id,
    calculate_growth_rate,
    format_percentage,
)


def main():
    """Compute the YoY growth rate for Aeronautics operating profit (2014 vs 2013).

    Logical sequence:
    1. Resolve the human-readable segment name ("Aeronautics") to its numerical ID.
    2. Retrieve operating-profit figures for 2014 and 2013 using that ID.
    3. Calculate the year-over-year growth rate as a percentage.
    4. Format the number with a single decimal place and write it to --output.
    """

    parser = argparse.ArgumentParser(
        description="Derive Aeronautics 2014 operating-profit growth rate using augmented tools.")
    parser.add_argument(
        "--output", required=True, help="Destination file for the final answer string.")
    args = parser.parse_args()

    # Step 1 – translate segment name → internal identifier
    aeronautics_id = get_segment_identifier("Aeronautics")

    # Step 2 – pull operating-profit figures (in millions USD)
    profit_2014 = get_annual_operating_profit_by_id(aeronautics_id, 2014)
    profit_2013 = get_annual_operating_profit_by_id(aeronautics_id, 2013)

    # Step 3 – compute growth rate
    growth_pct = calculate_growth_rate(profit_2014, profit_2013)

    # Step 4 – human-readable formatting
    answer = format_percentage(growth_pct, decimals=1)

    # Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # For developer convenience (when run manually)
    print(answer)


if __name__ == "__main__":
    main()
