import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
#  Our own modules
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import generate_augmented_db
from tools_augmented import (
    find_rsu_record_id,
    get_units_thousands_by_record,
    get_fair_value_by_record,
    multiply,
)

# Absolute location of the SQLite DB used by every component
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------

def _db_has_augmented_schema(db_path: Path) -> bool:
    """Return *True* if the given SQLite file already has the expected tables."""
    if not db_path.exists():
        return False

    try:
        conn = sqlite3.connect(db_path)
        cur = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='rsu_records';"
        )
        present = cur.fetchone() is not None
        return present
    finally:
        conn.close()


def _ensure_augmented_db_exists() -> None:
    """Create (or recreate) the augmented DB so that required tables exist."""
    if not _db_has_augmented_schema(DB_PATH):
        # (Re)generate the DB with the augmented schema + data
        generate_augmented_db(DB_PATH)


# ---------------------------------------------------------------------------
#  Main deterministic plan (step-7)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the value of non-vested RSUs at 31-Dec-2009 using the augmented DB and tools."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # 0️⃣  Make sure the database with the *augmented* schema is available
    _ensure_augmented_db_exists()

    # 1️⃣  Resolve the rsu_record id for (row_label="nonvested", date="2009-12-31")
    record_id = find_rsu_record_id("nonvested", "2009-12-31")
    if record_id is None:
        raise RuntimeError("Target RSU record not found even after DB regeneration.")

    # 2️⃣  Fetch the two required metrics
    units_thousands = get_units_thousands_by_record(record_id)
    fair_value      = get_fair_value_by_record(record_id)
    if units_thousands is None or fair_value is None:
        raise RuntimeError("Missing metrics for target RSU record.")

    # 3️⃣  Calculate the total value (still expressed in thousands of USD)
    total_value_thousands = multiply(units_thousands, fair_value)

    # 4️⃣  Format answer with a single decimal place to match disclosure style
    answer = f"{total_value_thousands:.1f}"

    # 5️⃣  Persist
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
