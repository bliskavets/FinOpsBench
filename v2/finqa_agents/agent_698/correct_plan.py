import argparse

from tools import get_rent_expense_for_year, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute % change in SG&A rent expense from 2015 to 2016 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to a file where the final answer will be written.")
    args = parser.parse_args()

    # Step 1: fetch rent expense numbers (in millions USD) for each year via the database abstraction layer.
    rent_2015 = get_rent_expense_for_year(2015)
    rent_2016 = get_rent_expense_for_year(2016)

    # Step 2: compute the percentage change.
    answer = calculate_percentage_change(rent_2015, rent_2016)

    # Step 3: persist answer so the evaluation script can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
