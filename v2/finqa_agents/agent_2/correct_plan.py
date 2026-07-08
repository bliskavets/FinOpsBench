import argparse
import os
import sqlite3

# Import the data-access tools that the *agent* will ultimately use.
from tools import (
    get_aircraft_fuel_expense_mil,
    get_fuel_expense_percent_of_total,
)

# We also reuse the helper functions that create / populate the DB so that the
# script is **self-sufficient** even if the evaluation harness did **not** run
# `synthetic_db_generator.py` beforehand.
from synthetic_db_generator import create_schema, populate_data

_DB_PATH = "synthetic_finance.db"  # Must stay in-sync with tools.py


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _ensure_database_exists(db_path: str = _DB_PATH) -> None:
    """Create and populate the SQLite DB *iff* it is missing.

    The evaluation harness *should* invoke `synthetic_db_generator.py` prior to
    running this script, but we guard against the situation where it forgets to
    do so (which is precisely what triggered the earlier failure).
    """

    if os.path.exists(db_path):  # Happy path – nothing to do
        return

    # Create parent directory if necessary (handles relative & absolute paths)
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Build the database from scratch using the same helpers as the generator
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


# ---------------------------------------------------------------------------
# Core finance logic
# ---------------------------------------------------------------------------

def compute_total_operating_expenses(year: int) -> int:
    """Return total operating expenses for *year* (in millions, rounded)."""

    # Make sure the DB is present **before** calling any tools that rely on it
    _ensure_database_exists()

    fuel_expense = get_aircraft_fuel_expense_mil(year)
    percent = get_fuel_expense_percent_of_total(year)

    if fuel_expense is None or percent is None:
        raise ValueError(f"Required data for year {year} not found in the database.")

    total_operating_expenses = fuel_expense / (percent / 100.0)
    return int(round(total_operating_expenses))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute total operating expenses for 2018 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_total_operating_expenses(2018)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
