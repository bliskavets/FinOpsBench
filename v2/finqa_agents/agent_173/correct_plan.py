import argparse

from tools import (
    get_basic_weighted_shares,
    calculate_percentage_change,
    format_percentage,
)


def main():
    # Step 1: Retrieve the required values from the database via tools.
    value_2016 = get_basic_weighted_shares(2016)
    value_2015 = get_basic_weighted_shares(2015)

    # Step 2: Compute the percentage change (2015 -> 2016).
    pct_change = calculate_percentage_change(value_2016, value_2015)

    # Step 3: Format the result as a percentage string.
    answer = format_percentage(pct_change, decimals=1)

    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage change in basic weighted-average shares from 2015 to 2016."
    )
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w") as f:
        f.write(result)
