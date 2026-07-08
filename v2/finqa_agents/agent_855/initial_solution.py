import argparse
import json

def main():
    parser = argparse.ArgumentParser(description="Compute 5-year return of the S&P 500 index from provided scenario table.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    # Manually encode the relevant part of the table contained in the scenario description.
    # Keys are years; values are cumulative dollar returns for the S&P 500 index assuming $100 invested on 12/31/2010.
    sp500_cumulative_returns = {
        2010: 100.00,
        2011: 102.11,
        2012: 118.44,
        2013: 156.78,
        2014: 178.22,
        2015: 180.67
    }

    initial_value = sp500_cumulative_returns[2010]
    final_value = sp500_cumulative_returns[2015]

    five_year_return_pct = (final_value - initial_value) / initial_value * 100  # percentage

    # Format to two decimal places followed by percent sign, matching the expected answer formatting.
    answer = f"{five_year_return_pct:.2f}%"

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()