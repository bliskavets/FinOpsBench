import argparse
from typing import List

# Import the tools we exposed for the agent
from tools import (
    list_years_with_loc_security,
    get_loc_security_percentage,
    calculate_average,
)

"""
correct_plan.py
----------------
This script shows – step-by-step – how a *non-agent* programme can reach the
answer using ONLY the officially exposed tools from `tools.py`.

Plan
====
1. Ask the database which fiscal years have standby-letter-of-credit security
   data.  (`list_years_with_loc_security()`)
2. From that list keep only the two years requested by the question (2008 and
   2007).  The question wording guarantees those two exist but the database
   might hold additional years, so we filter defensively.
3. For each of the two years, retrieve the secured-percentage figure via
   `get_loc_security_percentage(year)`.
4. Pass the two percentages to `calculate_average()` to obtain the arithmetic
   mean.
5. Round to the nearest whole percent and append the percent sign so that the
   format exactly matches the expected answer: e.g. "68%".
6. Write the result to the path supplied via `--output`.
"""

TARGET_YEARS = {2008, 2007}


def fetch_percentages(years: List[int]) -> List[int]:
    """Helper that pulls secured-percentages for *years* appearing in
    TARGET_YEARS, preserving the chronological order supplied in *years*.
    """
    selected = []
    for yr in years:
        if yr in TARGET_YEARS:
            selected.append(get_loc_security_percentage(yr))
    if len(selected) != len(TARGET_YEARS):
        missing = TARGET_YEARS.difference(years)
        raise ValueError(f"Database lacked required data for years: {missing}")
    return selected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1 – discover available years
    available_years = list_years_with_loc_security()  # e.g. [2008, 2007]

    # Step 2 – fetch the percentages for 2008 and 2007
    percentages = fetch_percentages(available_years)

    # Step 3 – average them
    avg_value = calculate_average(percentages)

    # Step 4 – round and format
    rounded_avg = round(avg_value)
    answer = f"{rounded_avg}%"  # Expected string: "68%"

    # Step 5 – output
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
