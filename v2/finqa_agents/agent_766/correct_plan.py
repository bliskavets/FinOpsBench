import argparse
from typing import List

# Import the public tools the agent (and this reference plan) are allowed to
# use.  They provide ONLY high-level, read-only access to the SQLite database.
from tools import list_years, get_rental_amount

CATEGORY = "contingent rental"  # The rental expense category of interest


def select_relevant_years(all_years: List[int], count: int = 3) -> List[int]:
    """Pick the most recent *count* years from a list returned by list_years().
    The years are expected to be in descending order already, but we sort just
    to be safe.  Returns them in DESC order so the downstream logic is stable.
    """
    return sorted(all_years, reverse=True)[:count]


def compute_average_contingent_rental() -> float:
    """Core logic to compute the average contingent rental across the most
    recent three available years in the DB.
    """
    # 1. Discover what years are available in the dataset.
    years_available = list_years()  # e.g., [2008, 2007, 2006]

    # 2. Select the latest three distinct years (per the task statement).
    target_years = select_relevant_years(years_available, count=3)

    # 3. Retrieve the contingent rental figure for each selected year.
    amounts = [get_rental_amount(CATEGORY, yr) for yr in target_years]

    # 4. Compute the arithmetic mean.
    average = sum(amounts) / len(amounts)
    return average


def main(output_path: str):
    average_value = compute_average_contingent_rental()

    # The desired format (per project instructions and initial solution) is a
    # single number rounded to one decimal place, as a string.
    answer_str = f"{average_value:.1f}"

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Reference correct plan that derives the average contingent rental amount via provided tools."  # noqa: E501
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the output file where the computed answer will be stored.",
    )
    args = parser.parse_args()
    main(args.output)
