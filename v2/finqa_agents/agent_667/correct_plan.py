import argparse
from tools import get_year_end_shares, calculate_average

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # Step 1 – retrieve inputs for the average
    begin_of_2009 = get_year_end_shares(2008)  # ending 2008 balance = beginning 2009 balance
    end_of_2009 = get_year_end_shares(2009)    # ending 2009 balance

    # Step 2 – compute arithmetic mean
    avg_balance = calculate_average([begin_of_2009, end_of_2009])

    # Step 3 – persist answer with single-decimal formatting
    with open(args.output, "w") as f:
        f.write(f"{avg_balance:.1f}")

if __name__ == "__main__":
    main()
