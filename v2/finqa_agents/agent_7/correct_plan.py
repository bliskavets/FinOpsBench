import argparse
import os
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Local imports – these were produced in earlier steps                    
# ---------------------------------------------------------------------------
from tools import (
    get_net_earnings_amount,
    get_operating_cash_flow_amount,
    calculate_percentage,
)

# *synthetic_db_generator.py* contains utility functions for building the DB
# we rely on.  Importing it allows us to (re-)create the DB if it does not
# exist (for instance, when this script is executed in a fresh environment).
try:
    import synthetic_db_generator as _dbgen
except ImportError:  # pragma: no cover – should never happen in eval env
    _dbgen = None  # type: ignore


# ---------------------------------------------------------------------------
# Helpers                                                                    
# ---------------------------------------------------------------------------
DEFAULT_DB_PATH = Path(__file__).with_name("financials.db")

def _db_needs_creation(db_path: Path) -> bool:
    """Return *True* if the SQLite DB is missing **or** lacks the required
    `financial_metrics` table.
    """
    if not db_path.exists():
        return True
    try:
        conn = sqlite3.connect(str(db_path))
        with conn:
            cur = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='financial_metrics';"
            )
            row = cur.fetchone()
            return row is None
    finally:
        conn.close()


def _ensure_database_present():
    """Create the synthetic database **iff** it is missing or incomplete."""
    if _db_needs_creation(DEFAULT_DB_PATH):
        if _dbgen is None:
            raise RuntimeError("synthetic_db_generator.py is not importable – cannot create DB.")
        # Use the helper functions directly instead of spawning a new process
        if DEFAULT_DB_PATH.exists():
            os.remove(DEFAULT_DB_PATH)
        conn = _dbgen.create_connection(DEFAULT_DB_PATH)
        try:
            _dbgen.create_tables(conn)
            _dbgen.populate_data(conn)
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# Main logic                                                                 
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of net earnings to net cash from operations for 2019, ensuring DB availability first."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Make sure the database backing our tools exists & is populated
    _ensure_database_present()

    # 2️⃣  Fetch the metrics via abstraction tools
    net_earnings = get_net_earnings_amount(2019)
    operating_cash_flow = get_operating_cash_flow_amount(2019)

    # 3️⃣  Compute the requested ratio as a percentage, rounded to one decimal
    answer = calculate_percentage(net_earnings, operating_cash_flow, rounding=1)

    # 4️⃣  Persist the result for evaluation harness
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
