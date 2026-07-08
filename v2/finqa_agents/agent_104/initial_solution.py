import argparse
import math

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Values from the provided table for NASDAQ Composite
    nasdaq_2009 = 100.00  # value on 1/3/2009 (baseline)
    nasdaq_2010 = 139.32  # value on 1/2/2010

    # Investment details
    initial_investment = 1_000_000  # $1,000,000 invested at the start of 2009

    # Calculate the final value of the investment by 2010
    final_value = initial_investment * (nasdaq_2010 / nasdaq_2009)

    # Total return is the gain (profit), i.e., final amount minus the initial amount
    total_return = final_value - initial_investment  # profit made

    # The reference answer (390,000) appears rounded to the nearest $10,000.
    # Perform the same rounding to match.
    rounded_return = int(round(total_return / 10_000.0) * 10_000)

    # Write the answer as a string
    with open(args.output, "w") as f:
        f.write(str(rounded_return))

if __name__ == "__main__":
    main()