import argparse
from tools import (
    get_tangible_book_value,
    get_cash_and_investment_total,
    calculate_percentage,
)


TARGET_DATE = "2009-12-31"  # ISO date for which the metrics are required


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of tangible book value comprised of cash + cash equivalents + mutual fund investments."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Pull the needed figures via the provided tool abstractions.
    tangible_book_value = get_tangible_book_value(TARGET_DATE)  # in billions USD
    cash_and_investments = get_cash_and_investment_total(TARGET_DATE)  # in billions USD

    # Step 2: Calculate the percentage using the helper tool.
    percentage = calculate_percentage(cash_and_investments, tangible_book_value)

    answer = f"{percentage}%"  # Expected to be "64%" for 2009-12-31

    # Step 3: Persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
