import argparse
import sqlite3
from pathlib import Path

# 1️⃣  Import the *augmented* DB builder so we can (re-)create the DB if needed
from synthetic_db_generator_augmented import create_db  # type: ignore

# 2️⃣  Import the higher-level tool layer that sits on top of the augmented DB
from tools_augmented import (
    list_end_of_year_balances,
    filter_balances_by_award_type,
    compute_percentage_change,
)


DB_PATH = Path("synthetic_finance.db")  # single point of truth for DB location
AWARD_TYPE_NAME = "non-vested performance awards"


# ---------------------------------------------------------------------------
# Helper: ensure the augmented DB exists *and* has the expected schema
# ---------------------------------------------------------------------------

def _db_has_augmented_schema(db_path: Path) -> bool:
    """Return True iff `award_balance` table exists in the SQLite file."""
    if not db_path.exists():
        return False

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = 'award_balance'
        """
    )
    found = cur.fetchone() is not None
    conn.close()
    return found


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute % change in non-vested performance awards (2012 → 2013)."""
    parser = argparse.ArgumentParser(description="Correct plan using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # 💾  Ensure the augmented DB is ready for use --------------------------------
    if not _db_has_augmented_schema(DB_PATH):
        # (Re)create the DB with full augmented schema & data.
        create_db(DB_PATH)

    # 1️⃣  Retrieve end-of-year balance dictionaries for the two fiscal years
    balances_2012 = list_end_of_year_balances(2012)
    balances_2013 = list_end_of_year_balances(2013)

    # 2️⃣  Extract the specific award type we care about
    awards_2012 = filter_balances_by_award_type(balances_2012, AWARD_TYPE_NAME)
    awards_2013 = filter_balances_by_award_type(balances_2013, AWARD_TYPE_NAME)

    # 3️⃣  Compute the percentage change
    answer = compute_percentage_change(awards_2012, awards_2013)

    # 4️⃣  Persist the answer so the evaluation harness can pick it up
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()