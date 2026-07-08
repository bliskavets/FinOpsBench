import argparse
from typing import List

# Import the public tool functions that the agent will also have access to
from tools import (
    list_available_backlog_years,
    get_backlog_at_year_end,
    average,
)


def compute_average_backlog(start_year: int, end_year: int) -> int:
    """Compute the average backlog (in millions) between *start_year* and *end_year* inclusive.

    The function follows a multi-step process that mirrors how an agent is
    expected to reason with the available tools:

    1. Discover which backlog years exist in the database using the
       `list_available_backlog_years` tool.
    2. Filter that list to retain only the years inside the requested range.
    3. For every relevant year, obtain the backlog figure through
       `get_backlog_at_year_end`.
    4. Compute the arithmetic mean with the `average` helper.
    5. Cast the result to *int* because the expected answer format is an
       integer (no decimals).
    """
    # 1. Discover the universe of available years
    available_years: List[int] = list_available_backlog_years()

    # 2. Keep only the years between start_year and end_year (inclusive)
    target_years: List[int] = [y for y in available_years if start_year <= y <= end_year]
    if not target_years:
        raise ValueError("No backlog data available in the requested time span.")

    # 3. Fetch backlog values for each selected year
    backlog_values: List[int] = [get_backlog_at_year_end(y) for y in target_years]

    # 4. Compute the average
    avg_value: float = average(backlog_values)

    # 5. Return as integer (the business report rounds to whole millions)
    return int(avg_value)


def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute average backlog 2013-2015")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    # The question asks for the average from 2013 to 2015, inclusive
    answer_int: int = compute_average_backlog(2013, 2015)

    # Write the result so the evaluation harness can read it
    with open(args.output, "w") as f_out:
        f_out.write(str(answer_int))


if __name__ == "__main__":
    main()
