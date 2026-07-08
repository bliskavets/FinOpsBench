import argparse

# Import the public tools that have been prepared for the synthetic environment
from tools import (
    get_us_owned_square_feet,
    get_us_total_square_feet,
    calculate_percentage,
)

def main():
    """Derive the required percentage using only the exposed tools.

    Steps
    -----
    1. Query the square-footage of *owned* facilities in the U.S.
    2. Query the square-footage of *total* facilities in the U.S.
    3. Feed the two figures into the generic percentage helper to format the
       result exactly as requested (one decimal place followed by "%").
    4. Persist the answer to the path provided via ``--output``.
    """

    parser = argparse.ArgumentParser(description="Compute answer using tools")
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # 1. & 2. Obtain raw numbers from the dedicated lookup tools
    owned_sqft_us = get_us_owned_square_feet()      # returns 31.5
    total_sqft_us = get_us_total_square_feet()      # returns 34.0

    # 3. Convert to percentage string using shared helper
    answer = calculate_percentage(owned_sqft_us, total_sqft_us, decimals=1)

    # 4. Persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
