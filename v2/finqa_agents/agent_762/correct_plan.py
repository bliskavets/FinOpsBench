import argparse
from tools import get_balance_on, compute_percentage_growth, format_percentage_one_decimal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: fetch required balances via tools
    start_date = "2015-01-01"
    end_date = "2015-12-31"

    start_balance = get_balance_on(start_date)
    end_balance = get_balance_on(end_date)

    # Step 2: compute growth percentage
    growth_raw = compute_percentage_growth(start_balance, end_balance)

    # Step 3: format as one-decimal percentage string
    answer = format_percentage_one_decimal(growth_raw)

    # write to file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
