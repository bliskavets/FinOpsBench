import argparse
from typing import List

# Import the tools we prepared for the agent
from tools import (
    get_available_years_interest_penalties,
    get_interest_penalties_for_year,
)


LOWER_BOUND = 2001
UPPER_BOUND = 2013


def get_relevant_years(years: List[int]) -> List[int]:
    """Filter *years* so that only those within the inclusive range 2001-2013
    are kept and return them in ascending order."""
    return sorted([y for y in years if LOWER_BOUND <= y <= UPPER_BOUND])


def compute_average_interest_penalties() -> float:
    """Use the exposed tools to obtain the average liabilities (in millions)
    for interest & penalties on unrecognised tax benefits between 2001 and
    2013 (inclusive)."""

    # 1. Ask the DB which fiscal years it has information for.
    available_years = get_available_years_interest_penalties()

    # 2. Keep only the years that fall in the required window.
    relevant_years = get_relevant_years(available_years)
    if not relevant_years:
        raise RuntimeError("No interest & penalty data found for 2001-2013 range.")

    # 3. Retrieve the numeric amounts for every relevant year.
    amounts = []
    for year in relevant_years:
        amount = get_interest_penalties_for_year(year)
        if amount is None:
            # The abstraction of the DB should guarantee this does not happen,
            # but we play safe.
            continue
        amounts.append(amount)

    if not amounts:
        raise RuntimeError("No numeric amounts retrieved for the selected years.")

    # 4. Compute the arithmetic mean.
    avg = sum(amounts) / len(amounts)
    return avg


def main(output_path: str):
    average_value = compute_average_interest_penalties()

    # Format to one decimal place, following the sample answer style "11.3"
    answer = f"{average_value:.1f}"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the correct answer for the synthetic task.")
    parser.add_argument("--output", required=True, help="Path of the file to write the answer to.")
    args = parser.parse_args()

    main(args.output)
