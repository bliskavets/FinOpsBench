import argparse
from typing import List

# Import the tools created in tools.py
from tools import (
    list_available_years_for_basic_net_income,
    get_basic_net_income_available_for_common_shares,
    calculate_percent_change,
)


def choose_relevant_years(available_years: List[int]) -> tuple[int, int]:
    """Pick the consecutive pair of years 2001 ➜ 2002 that the question refers to.

    Raises
    ------
    ValueError
        If either 2001 or 2002 is missing from the database.
    """
    if 2001 not in available_years or 2002 not in available_years:
        raise ValueError("Both 2001 and 2002 must exist in the database to solve the task.")
    return 2001, 2002


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in basic net income available for common shares from 2001 to 2002."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # 1. Discover what years we actually have data for.
    available_years = list_available_years_for_basic_net_income()

    # 2. Select the two specific years relevant for the question.
    year_2001, year_2002 = choose_relevant_years(available_years)

    # 3. Retrieve the figures for those years via the provided abstraction layer (tools).
    net_income_2001 = get_basic_net_income_available_for_common_shares(year_2001)
    net_income_2002 = get_basic_net_income_available_for_common_shares(year_2002)

    # 4. Compute the percent change using the helper from tools.
    percent_change = calculate_percent_change(net_income_2001, net_income_2002)

    # 5. Format as a percentage with one decimal place, matching the expected style (e.g., "42.6%").
    answer = f"{percent_change:.1f}%"

    # 6. Persist the answer so that the grading script can pick it up.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
