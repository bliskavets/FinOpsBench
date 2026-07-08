import argparse

from tools import (
    get_total_compensation_expense,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(description="Compute percentual increase in total compensation expense (2015→2016).")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 1. Fetch required figures via the provided abstraction layer (tools).
    expense_2015 = get_total_compensation_expense(2015)
    expense_2016 = get_total_compensation_expense(2016)

    # 2. Compute the percentage increase using the helper from tools.
    answer = compute_percentage_change(expense_2015, expense_2016, decimals=2)

    # 3. Persist the result.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()