import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Internal imports – our augmented DB generator & helper tools
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_database
from tools_augmented import (
    DB_PATH,
    get_total_trading_days,
    get_days_with_firm_gain_above,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Helper – check if augmented DB already exists and is usable
# ---------------------------------------------------------------------------

def _db_is_ready(db_path: Path) -> bool:
    """Return *True* iff the SQLite file exists and exposes the 2 augmented
    tables we expect (trading_days, division_results)."""
    if not db_path.exists():
        return False

    try:
        with sqlite3.connect(db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """SELECT name FROM sqlite_master WHERE type='table' AND name IN ('trading_days','division_results');"""
            )
            # Expect exactly 2 rows returned (but >=1 is good enough to know it's
            # an augmented DB, not the base one).
            return len(cur.fetchall()) == 2
    except sqlite3.Error:
        return False


# ---------------------------------------------------------------------------
# Main deterministic solution for the agent-evaluation answer
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of 2010 trading days with firm-wide gains above $210 million, using the *augmented* DB and tools."
    )
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    # 1️⃣  Make sure the augmented DB is present
    db_path = Path(DB_PATH)
    if not _db_is_ready(db_path):
        create_augmented_database(str(db_path))

    # 2️⃣  Fetch the raw numbers (multi-hop via abstraction tools)
    YEAR = 2010
    THRESHOLD_MIL = 210.0

    total_trading_days = get_total_trading_days(YEAR)
    days_above_threshold = get_days_with_firm_gain_above(YEAR, THRESHOLD_MIL)

    # 3️⃣  Calculate percentage (rounded to one decimal place)
    percent = calculate_percentage(days_above_threshold, total_trading_days, decimals=1)
    answer_str = f"{percent}%"  # e.g. "4.6%"

    # 4️⃣  Persist answer for the evaluation harness
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()