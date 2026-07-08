import argparse
from typing import List

# Import the abstractions ("tools") that interact with the database
from tools import (
    list_years_with_interest_expense,
    get_interest_expense_for_year,
    add_values,
)


def compute_total_interest(years: List[int]) -> int:
    """Helper that fetches the interest-expense figures for *years* and returns
    their arithmetic sum (in thousands of USD).
    """
    # Step 1 – fetch individual yearly amounts via the dedicated tool
    yearly_amounts = [get_interest_expense_for_year(y) for y in years]

    # Step 2 – add them up using the numerical helper tool
    return add_values(yearly_amounts)


def main():
    parser = argparse.ArgumentParser(
        description="Compute total interest expense for long-term subordinated notes (2014-2016)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Discover which calendar years have data available for the relevant notes
    available_years = list_years_with_interest_expense()

    # For this task we only need the span 2014–2016, so filter accordingly
    target_years = [y for y in available_years if 2014 <= y <= 2016]

    # Compute the aggregate using our helper function
    total_interest_thousands = compute_total_interest(target_years)

    # Persist the answer as plain text so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(str(total_interest_thousands))


if __name__ == "__main__":
    main()
