import argparse
from pathlib import Path
import sqlite3

# ---------------------------------------------------------------------------
# Internal imports – our lightweight DB generator & helper tools
# ---------------------------------------------------------------------------
from synthetic_db_generator import create_database  # noqa – local module
from tools import (
    DB_PATH,  # the canonical path used inside *tools.py*
    get_total_trading_days,
    get_days_with_gain_above,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _db_is_ready(db_path: Path) -> bool:
    """Return *True* iff the SQLite file exists **and** contains the expected
    table `market_daily_results`.  This helps us decide whether we must invoke
    `create_database()` to (re-)generate synthetic data.
    """
    if not db_path.exists():
        return False

    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """SELECT name FROM sqlite_master WHERE type='table' AND name='market_daily_results';"""
            )
            return cur.fetchone() is not None
    except sqlite3.Error:
        # Corrupt DB or other problem – better to recreate it.
        return False


# ---------------------------------------------------------------------------
# Main – deterministic computation of the required percentage
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of 2010 trading days with gains above $210 million."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Make sure the synthetic database exists and is populated
    # ---------------------------------------------------------------------
    if not _db_is_ready(Path(DB_PATH)):
        # (Re)create DB at the canonical path so that *tools.py* can access it.
        create_database(str(DB_PATH))

    # ---------------------------------------------------------------------
    # 2️⃣  Retrieve the raw numbers via abstraction tools
    # ---------------------------------------------------------------------
    YEAR = 2010
    THRESHOLD_MIL = 210.0

    total_days = get_total_trading_days(YEAR)
    days_above_threshold = get_days_with_gain_above(YEAR, THRESHOLD_MIL)

    # ---------------------------------------------------------------------
    # 3️⃣  Convert to percentage (one decimal place) & format
    # ---------------------------------------------------------------------
    percent = calculate_percentage(days_above_threshold, total_days, decimals=1)
    answer = f"{percent}%"  # e.g., "4.6%"

    # ---------------------------------------------------------------------
    # 4️⃣  Persist the answer
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()