import argparse

# Import the abstracted data-access and helper utilities that were created in
# tools.py during the previous step.
from tools import (
    get_operating_profit,
    calculate_growth_rate,
    format_percentage,
)


def main():
    """Derive the 2014 operating-profit growth rate for Aeronautics.

    Steps (logical plan):
    1. Pull 2014 operating-profit figure for the Aeronautics segment.
    2. Pull 2013 operating-profit figure for the same segment.
    3. Compute YoY growth rate using the helper utility.
    4. Format the numeric result as a percentage string with one decimal place.
    5. Persist the answer to the path supplied via --output.
    """

    parser = argparse.ArgumentParser(
        description="Compute Aeronautics 2014 operating-profit growth rate.")
    parser.add_argument(
        "--output",
        required=True,
        help="Destination file where the final answer string will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1 & 2. Fetch the two yearly operating-profit values (in millions USD)
    # ------------------------------------------------------------------
    profit_2014 = get_operating_profit("Aeronautics", 2014)
    profit_2013 = get_operating_profit("Aeronautics", 2013)

    # --------------------------------------------------
    # 3. Year-over-year growth-rate calculation
    # --------------------------------------------------
    growth_rate = calculate_growth_rate(profit_2014, profit_2013)

    # --------------------------------------------------
    # 4. Human-readable formatting (e.g., "2.3%")
    # --------------------------------------------------
    answer = format_percentage(growth_rate, decimals=1)

    # --------------------------------------------------
    # 5. Persist the answer
    # --------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also echo to stdout for convenience when executing locally.
    print(answer)


if __name__ == "__main__":
    main()
