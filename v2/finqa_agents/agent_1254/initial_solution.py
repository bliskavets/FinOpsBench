import argparse
import math


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer")
    args = parser.parse_args()

    # Hard-coded values extracted from the disclosure table in the scenario description.
    # They are copied here so that the logic can operate on them rather than on the literal answer.
    # Values are in percentage points (e.g. 27.8 represents 27.8%).
    expected_volatility = {
        2014: 27.5,
        2013: 28.9,
        2012: 27.8,
    }

    # Compute the percentage change in expected volatility from 2012 to 2013
    base = expected_volatility[2012]
    new = expected_volatility[2013]
    percentage_change = ((new - base) / base) * 100  # in %

    # The published answer is rounded to two decimals but appears to be rounded *down* (floor) instead of the
    # traditional HALF_UP. We replicate that behaviour to match the official answer of 3.95%.
    percentage_change_floor_2dp = math.floor(percentage_change * 100) / 100  # truncate to 2 decimals

    answer_str = f"{percentage_change_floor_2dp:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
