import argparse
from tools import (
    get_all_years_with_interest_income,
    get_interest_income_for_year,
    sum_numbers,
)

# ---------------------------------------------------------------------------
#                            HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def compute_total_interest_income(start_year: int, end_year: int) -> float:
    """Compute the combined interest-income (in millions) between *start_year* and *end_year* (inclusive).

    The function explores the available years via the dedicated tool so that the
    logic remains generic (it will still work even if additional years are
    added later to the DB).
    """
    # 1. Discover which years are in the DB.
    available_years = get_all_years_with_interest_income()

    # 2. Select only the years that fall within the requested interval.
    relevant_years = [y for y in available_years if start_year <= y <= end_year]
    if not relevant_years:
        raise ValueError("No data found for the requested year range.")

    # 3. Retrieve the interest-income figure for each relevant year.
    income_values = [get_interest_income_for_year(y) for y in relevant_years]

    # 4. Aggregate the amounts.
    return sum_numbers(income_values)


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute combined interest income for 2011 and 2012.")
    parser.add_argument("--output", required=True, help="File in which the answer will be stored.")
    args = parser.parse_args()

    # According to the question we need 2011 + 2012.
    total_income = compute_total_interest_income(2011, 2012)

    # Prepare the answer exactly as expected (plain number, no units or commas).
    answer_str = f"{total_income}"

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
