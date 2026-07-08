import argparse

# Import tools created in tools.py
from tools import get_balance_at_end_of_year, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the required balances for the two years in question.
    balance_2016 = get_balance_at_end_of_year(2016)
    balance_2018 = get_balance_at_end_of_year(2018)

    # Step 2: Compute the percentage increase from 2016 to 2018.
    percent_increase = calculate_percentage_change(balance_2016, balance_2018, decimals=2)

    # Step 3: Format answer with a percent sign, matching the expected output format.
    answer = f"{percent_increase}%"

    # Persist answer to the designated output path.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()