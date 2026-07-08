import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Values extracted from the scenario description / table
    # Highest share price during the quarter ended December 31, 2007
    highest_q4_2007 = 46.53
    # Closing price on February 29, 2008
    closing_price_feb_29_2008 = 38.44

    # Compute growth rate (percentage change)
    growth_rate = ((closing_price_feb_29_2008 - highest_q4_2007) / highest_q4_2007) * 100.0

    # Round to one decimal place as shown in the expected answer
    growth_rate_rounded = round(growth_rate, 1)

    # Format as percentage string with sign
    answer = f"{growth_rate_rounded}%"

    # Save the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()