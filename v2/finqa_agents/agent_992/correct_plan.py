import argparse
from tools import (
    get_maturities_of_long_term_debt,
    get_total_contractual_obligations,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # Year of interest
    year = 2009

    # Use the provided tools to fetch data from the synthetic database
    long_term_debt = get_maturities_of_long_term_debt(year)  # in millions
    total_obligations = get_total_contractual_obligations(year)  # in millions

    # Calculate percentage and round to nearest whole percent
    percentage = round((long_term_debt / total_obligations) * 100)
    answer = f"{percentage}%"

    # Write the answer to the requested output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
