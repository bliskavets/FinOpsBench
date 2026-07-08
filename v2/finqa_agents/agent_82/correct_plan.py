import argparse

from tools import (
    fetch_pension_expense_including_special_items,
    calculate_decrease,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the decrease in pension expenses between 2018 and 2019.")
    parser.add_argument("--output", required=True, help="Path where the answer will be stored")
    args = parser.parse_args()

    # Step-1: retrieve the required numbers via the dedicated abstraction tools
    expense_2018 = fetch_pension_expense_including_special_items(2018)
    expense_2019 = fetch_pension_expense_including_special_items(2019)

    # Step-2: compute the decrease using the provided helper tool
    decrease = calculate_decrease(expense_2018, expense_2019)

    # Step-3: write the result out as a string so that the evaluator can compare it
    with open(args.output, "w") as f:
        f.write(str(decrease))


if __name__ == "__main__":
    main()
