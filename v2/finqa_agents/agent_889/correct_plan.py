import argparse
from typing import List

import tools

"""correct_plan.py
-------------------
This script demonstrates *how* a reasoning agent *could* reach the solution
using only the public tools defined in tools.py.
It purposefully mimics a multi-hop tool-calling trajectory:

1. Discover which fiscal years have operating-margin data by calling
   list_years_with_available_operating_margin().
2. Fetch the operating-margin for every discovered year via
   get_operating_margin_for_year(year).
3. Calculate the arithmetic mean of all collected margins using
   calculate_average(values).
4. Compute the absolute difference between the 2014 margin and the
   previously obtained average with compute_absolute_difference().
5. Convert that numeric result into a human-readable percentage string via
   format_as_percentage().

No hidden shortcuts or hard-coded answers – every numeric value comes from the
SQLite database that synthetic_db_generator.py creates.
"""

def main(year_of_interest: int = 2014) -> str:  # returns the final answer string
    # 1. Discover available years (newest → oldest, per the tool implementation)
    available_years: List[int] = tools.list_years_with_available_operating_margin()
    if year_of_interest not in available_years:
        raise ValueError(
            f"Year {year_of_interest} not found in the database (available: {available_years})."
        )

    # 2. Collect margins for **all** available years
    margins: List[float] = [
        tools.get_operating_margin_for_year(yr) for yr in available_years
    ]

    # 3. Compute the average margin across the dataset
    average_margin: float = tools.calculate_average(margins)

    # 4. Retrieve the margin for the specific year (redundant call but shows realistic flow)
    margin_2014: float = tools.get_operating_margin_for_year(year_of_interest)

    # 5. Absolute difference, rounded to 2 decimals
    diff_value: float = tools.compute_absolute_difference(margin_2014, average_margin)

    # 6. Pretty-print as percentage string (e.g., "0.87%")
    final_answer: str = tools.format_as_percentage(diff_value)
    return final_answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    answer_str = main()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)
