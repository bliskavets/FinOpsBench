import argparse
from typing import List

# Import the abstraction tools that sit on top of the finance database
from tools import list_available_years, fetch_capital_expenditure


def get_relevant_years(start: int, end: int) -> List[int]:
    """Determine which fiscal years between *start* and *end* (inclusive)
    actually exist in the database.
    Using the helper tool ``list_available_years`` allows the code to remain
    database-agnostic.
    """
    available = set(list_available_years())
    return [year for year in range(start, end + 1) if year in available]


def compute_average(values: List[float]) -> float:
    """Return the average of the supplied numbers rounded to one decimal place."""
    if not values:
        raise ValueError("No numeric values supplied for averaging.")
    return round(sum(values) / len(values), 1)


def main():
    parser = argparse.ArgumentParser(description="Compute average capital expenditures (2011-2013).")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # Step 1: figure out which of the target years (2011-2013) exist in the DB
    target_years = get_relevant_years(2011, 2013)

    # Step 2: retrieve the capital-expenditure amount for each target year via the dedicated tool
    expenditures = [fetch_capital_expenditure(year) for year in target_years]

    # Step 3: compute their average, rounded to one decimal place
    average_value = compute_average(expenditures)

    # Step 4: persist the result so the evaluation harness can pick it up
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(average_value))


if __name__ == "__main__":
    main()
