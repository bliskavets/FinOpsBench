import argparse
from tools import list_available_periods, get_average_price_for_period, compute_range

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the final answer')
    args = parser.parse_args()

    # Step 1: discover which periods have individual repurchase data
    periods = list_available_periods()  # expected ['october', 'november', 'december']

    # Step 2: fetch the average price for each of those periods
    avg_prices = [get_average_price_for_period(p) for p in periods]

    # Step 3: compute the mathematical range of the average prices
    price_range = compute_range(avg_prices)  # float rounded to 2 decimals

    # Step 4: write the answer as a string with two decimal places
    with open(args.output, 'w') as f:
        f.write(f"{price_range:.2f}")

if __name__ == '__main__':
    main()