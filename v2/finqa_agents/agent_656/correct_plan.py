import argparse

from tools import fetch_opening_balance, fetch_closing_balance, calculate_percentage_change

def main():
    parser = argparse.ArgumentParser(description="Compute percent change in warranty reserve for fiscal year 2006.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Obtain opening and closing balances for 2006 via the provided tools
    opening_2006 = fetch_opening_balance(2006)
    closing_2006 = fetch_closing_balance(2006)

    # Step 2: Calculate the percentage change using the dedicated tool
    answer = calculate_percentage_change(opening_2006, closing_2006)

    # Step 3: Persist the answer
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
