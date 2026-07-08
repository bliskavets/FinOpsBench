import argparse
import math

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The relevant piece of information extracted from the table contained in the
    # scenario description. We replicate that structure here so that the logic
    # for obtaining the answer is explicit and reproducible.
    # Year : operating profit in millions
    operating_profit_by_year = {
        2011: 645,
        2012: 737,
        2013: 905,
    }

    # Step-1: collect the profits for the required period (2011-2013 inclusive)
    years = [2011, 2012, 2013]
    profits = [operating_profit_by_year[year] for year in years]

    # Step-2: compute the arithmetic mean
    average_profit = sum(profits) / len(profits)

    # Step-3: the expected answer in the Q&A round-up is an integer ("762")
    # so we round to the nearest whole number.
    average_profit_int = int(round(average_profit))

    # Write the result as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(average_profit_int))

if __name__ == "__main__":
    main()