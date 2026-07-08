import argparse

from tools import get_severance_expense, calculate_percentage_decrease


def main(output_path: str):
    """Fetch the two yearly expense figures via the high-level tools and
    compute the percentage decrease between them.
    The final answer is written as a human-readable string like
    "83.67%" to the given output file.
    """

    # Step 1: obtain the expense numbers from the database via tools
    expense_2015 = get_severance_expense(2015)
    expense_2016 = get_severance_expense(2016)

    # Step 2: compute percentage decrease using the dedicated math tool
    pct_decrease = calculate_percentage_decrease(expense_2015, expense_2016)

    # Step 3: format and output
    answer = f"{pct_decrease}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute % decrease in severance expenses between 2015 and 2016.")
    parser.add_argument("--output", required=True, help="File to store the final answer")
    args = parser.parse_args()

    main(args.output)
