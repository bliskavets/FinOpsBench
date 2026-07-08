import argparse
from typing import List

# Import the abstractions that interact with the DB
from tools import (
    get_available_retirement_years,
    get_retirement_contribution_for_year,
    calculate_average,
)


def _filter_target_years(years: List[int]) -> List[int]:
    """Return only the years 2000, 2001 and 2002 from the provided list (if present)."""
    return [y for y in years if 2000 <= y <= 2002]


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average company 401(k) matching contribution for 2000-2002 using provided tools"
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: discover what years are available in the DB
    available_years = get_available_retirement_years()

    # Step 2: isolate the years relevant to the question (2000-2002)
    target_years = _filter_target_years(available_years)
    if len(target_years) != 3:
        raise ValueError("Expected contributions for 2000, 2001 and 2002 to be present in the database.")

    # Step 3: fetch contribution figures for each target year
    contributions = [get_retirement_contribution_for_year(y) for y in target_years]

    # Step 4: compute the arithmetic mean
    avg_contribution = calculate_average(contributions)

    # Step 5: write the result with 5 decimal places as in the reference answer
    with open(args.output, "w") as f:
        f.write(f"{avg_contribution:.5f}")


if __name__ == "__main__":
    main()
