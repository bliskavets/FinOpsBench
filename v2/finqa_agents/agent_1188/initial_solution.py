import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate of S&P 500 index from 2011 to 2016.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Manually recreate the relevant part of the table from the scenario description
    # Yearly values for the S&P 500 index extracted from the table in the scenario.
    sp500_values = {
        2011: 100.00,
        2012: 116.00,
        2013: 153.57,
        2014: 174.60,
        2015: 177.01,
        2016: 198.18,
    }

    start_year = 2011
    end_year = 2016

    start_value = sp500_values[start_year]
    end_value = sp500_values[end_year]

    # Compute growth rate as a percentage change from 2011 to 2016
    growth_rate = ((end_value / start_value) - 1) * 100

    # Round to one decimal place to match the required answer format
    growth_rate_str = f"{growth_rate:.1f}%"

    # Write the answer to the provided output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(growth_rate_str)


if __name__ == "__main__":
    main()