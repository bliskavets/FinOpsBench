import argparse

from tools import fetch_cash_and_equivalents, calculate_difference


def main():
    parser = argparse.ArgumentParser(description="Compute change in cash and equivalents from 2015 to 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # Step 1: obtain individual figures via the database abstraction tools
    cash_2016 = fetch_cash_and_equivalents(2016)
    cash_2015 = fetch_cash_and_equivalents(2015)

    # Step 2: compute the delta (2016 minus 2015)
    delta = calculate_difference(cash_2016, cash_2015)

    # Step 3: persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(delta))


if __name__ == "__main__":
    main()