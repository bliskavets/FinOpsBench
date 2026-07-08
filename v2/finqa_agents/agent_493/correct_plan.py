import argparse
from tools import get_cash_equivalents, get_interest_income, compute_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Fetch necessary data via tools
    cash_2016 = get_cash_equivalents(2016)      # denominator
    interest_2015 = get_interest_income(2015)   # numerator

    # Step 2: Compute percentage of 2015 interest income relative to 2016 cash balance
    percent_val = compute_percentage(interest_2015, cash_2016)

    # Step 3: Format answer
    answer = f"{percent_val}%"

    # Step 4: Persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
