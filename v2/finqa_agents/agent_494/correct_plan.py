import argparse

# Import the public tools created in tools.py
from tools import (
    get_other_earnings_amount,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute 2010 interest income as a percent of total other income using provided tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Fetch the necessary figures for fiscal year 2010
    interest_income_2010 = get_other_earnings_amount("interest_income", 2010)
    total_other_income_2010 = get_other_earnings_amount("total", 2010)

    # Step 2: Calculate the percentage using the helper tool
    answer = calculate_percentage(interest_income_2010, total_other_income_2010, decimals=1)

    # Step 3: Persist the answer so the grader can verify it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()