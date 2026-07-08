import argparse
import re
from typing import List

# Import the public tools created in `tools.py`
from tools import (
    list_rsu_vested_years,
    get_total_grant_date_fair_value,
)


def compute_growth_rate(old_value: float, new_value: float) -> float:
    """Return percentage growth from old_value to new_value."""
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with the requested decimals.

    A value of 22.0 with decimals=1 becomes "22%" (trailing .0 is stripped).
    """
    formatted = f"{value:.{decimals}f}%"
    # Remove trailing ".0" if present (e.g., "22.0%" -> "22%")
    formatted = re.sub(r"(?<=\d)\.0%$", "%", formatted)
    return formatted


def main():
    parser = argparse.ArgumentParser(description="Compute growth rate of RSU grant-date fair value from 2013 to 2014 using available tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which years are present (demonstrates one hop via tool)
    # ------------------------------------------------------------------
    available_years: List[int] = list_rsu_vested_years()

    # We need 2013 and 2014 specifically.
    target_years = (2013, 2014)
    for year in target_years:
        if year not in available_years:
            raise ValueError(f"Required year {year} not present in database: {available_years}")

    # ------------------------------------------------------------------
    # 2. Fetch total grant-date fair value for both years (second hop)
    # ------------------------------------------------------------------
    value_2013 = get_total_grant_date_fair_value(2013)
    value_2014 = get_total_grant_date_fair_value(2014)

    # ------------------------------------------------------------------
    # 3. Compute and format growth rate
    # ------------------------------------------------------------------
    growth_percentage = compute_growth_rate(value_2013, value_2014)
    answer = format_percentage(growth_percentage, decimals=1)

    # ------------------------------------------------------------------
    # 4. Persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()