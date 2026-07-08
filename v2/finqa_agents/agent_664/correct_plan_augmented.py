import argparse
import os
from typing import List

# 1️⃣  Ensure the augmented SQLite database exists *before* we call any tools
# ---------------------------------------------------------------------------
# In certain evaluation runs the database might not have been generated yet
# (or could have been overwritten by the non-augmented generator).  We therefore
# create the **canonical** augmented DB every time this script is executed so
# that downstream tool calls are guaranteed to succeed.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_augmented_db

db_path = "synthetic_finance.db"
# Always (re)build – it is idempotent and keeps the environment deterministic.
_build_augmented_db(db_path)

# 2️⃣  Now that the DB is present, we can safely import and use the tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_option_assumption_value,
    average_numbers,
)


ASSUMPTION_NAME = "expected_volatility"
START_YEAR = 2007
END_YEAR = 2009


def compute_average_expected_volatility(start_year: int, end_year: int) -> float:
    """Return the arithmetic mean of the ‘expected_volatility’ assumption for
    every fiscal year between *start_year* and *end_year* (inclusive)."""

    years: List[int] = list_available_fiscal_years(start_year, end_year)
    if not years:
        raise ValueError("No fiscal years were found in the specified range.")

    vols = [get_option_assumption_value(year, ASSUMPTION_NAME) for year in years]
    return average_numbers(vols)


def main() -> str:
    avg_vol = compute_average_expected_volatility(START_YEAR, END_YEAR)
    # Format as a percentage with two decimal places, e.g. “36.83%”
    return f"{avg_vol:.2f}%"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the average expected volatility for 2007–2009 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    answer_str = main()
    with open(args.output, "w") as fp:
        fp.write(answer_str)
