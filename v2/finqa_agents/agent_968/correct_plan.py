import argparse
from tools import get_cash_amount_for_year


def main():
    parser = argparse.ArgumentParser(description="Compute the cash difference between 2017 and 2016 using predefined tools.")
    parser.add_argument("--output", required=True, help="Path to write the resulting answer.")
    args = parser.parse_args()

    # Step 1: Retrieve cash amounts for the two years via the abstraction tools.
    cash_2017 = get_cash_amount_for_year(2017)
    cash_2016 = get_cash_amount_for_year(2016)

    # Step 2: Compute the difference (how much MORE cash in 2017 than 2016).
    difference = cash_2017 - cash_2016

    # Step 3: Persist the answer for evaluation.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()