import argparse

from tools import get_rent_expense, calculate_percent_increase


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percent increase in rent expense from 2012 to 2013 using the provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Retrieve the underlying figures through the abstraction layer (tools).
    expense_2012 = get_rent_expense(2012)  # in millions USD
    expense_2013 = get_rent_expense(2013)  # in millions USD

    # 2️⃣  Compute the year-over-year percentage change.
    percent_increase = calculate_percent_increase(expense_2012, expense_2013)

    # 3️⃣  Format according to common financial-reporting convention (one decimal place).
    answer = f"{percent_increase:.1f}%"

    # 4️⃣  Persist the answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
