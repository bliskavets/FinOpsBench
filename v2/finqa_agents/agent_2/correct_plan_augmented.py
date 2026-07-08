import argparse
import os
import sqlite3

# Import *augmented* toolset
from tools_augmented import (
    get_expense_amount_by_category,
    get_expense_ratio_to_total,
)

# Re-use DB creation logic from the augmented generator so the script is
# fully self-sufficient even if the evaluator forgot to build the DB first.
from synthetic_db_generator_augmented import create_schema, populate_data

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Helper – make sure DB exists                                                #
###############################################################################

def _ensure_db_exists(db_path: str = _DB_PATH) -> None:
    """Create and populate the SQLite DB *iff* missing.*"""
    if os.path.exists(db_path):
        return  # Happy path

    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)

###############################################################################
# Core finance logic                                                          #
###############################################################################

def compute_total_operating_expenses(year: int) -> int:
    """Compute total operating expenses (in millions) for the specified year.

    The calculation purposefully requires **two** tool calls so that any agent
    must perform a small reasoning chain:
        1. Obtain absolute Fuel expense for the year.
        2. Obtain what percentage of total expenses Fuel represents.
        3. Derive total = fuel / (pct / 100).
    """

    _ensure_db_exists()

    fuel_expense = get_expense_amount_by_category(year, "Fuel")
    pct_of_total = get_expense_ratio_to_total(year, "Fuel")

    if fuel_expense is None or pct_of_total is None:
        raise ValueError(f"Missing data required to compute total for {year}.")

    total_operating_expenses = fuel_expense / (pct_of_total / 100.0)
    return int(round(total_operating_expenses))

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser("Compute 2018 total operating expenses using augmented tools")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_total_operating_expenses(2018)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
