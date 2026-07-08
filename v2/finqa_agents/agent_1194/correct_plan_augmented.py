import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# INTERNAL – guarantee that the *augmented* database (with fiscal_years table)
# exists **before** any tools are invoked.  This protects us from situations
# where a previous script generated the simpler baseline DB that lacks the
# additional tables required by `tools_augmented`.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # local import

DB_PATH = Path("synthetic_finance.db")


def _ensure_augmented_db() -> None:
    """Create the augmented DB if it does not exist *or* is stale.

    A DB is considered *stale* if it lacks the critical table `fiscal_years`,
    which is introduced only in the augmented schema.  In that case we simply
    delete the file and rebuild it via `build_database`.
    """

    needs_rebuild = False

    if not DB_PATH.exists():
        needs_rebuild = True
    else:
        # Open a connection and test for the presence of the required table.
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='fiscal_years';")
                row = cur.fetchone()
                if row is None:
                    # Table missing – the DB is from the *baseline* generator.
                    needs_rebuild = True
        except sqlite3.DatabaseError:
            # Corrupt or otherwise unreadable DB – safer to rebuild.
            needs_rebuild = True

    if needs_rebuild:
        if DB_PATH.exists():
            DB_PATH.unlink()  # remove stale copy first
        build_database(DB_PATH)


# ---------------------------------------------------------------------------
# Import PUBLIC tools *after* the database is guaranteed to be correct.  This
# avoids the circular dependency where `tools_augmented` itself tries to read
# the DB during import time.
# ---------------------------------------------------------------------------
_ensure_augmented_db()

from tools_augmented import (
    get_fiscal_year_id,
    get_grant_type_id,
    fetch_grant_fair_value,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Core logic – identical to the earlier version but now guarded by the DB
# availability check.
# ---------------------------------------------------------------------------

def main() -> str:
    """Deterministically compute and return the benchmark answer (e.g. "1.1%")."""

    # Resolve surrogate keys
    fy2018_id = get_fiscal_year_id(2018)
    fy2017_id = get_fiscal_year_id(2017)
    psu_type_id = get_grant_type_id("PSU")

    # Fetch grant-date fair values
    fair_2018 = fetch_grant_fair_value(fy2018_id, psu_type_id)
    fair_2017 = fetch_grant_fair_value(fy2017_id, psu_type_id)

    # Compute % increase and format
    pct_change = calculate_percentage_change(fair_2018, fair_2017)
    return f"{round(pct_change, 1)}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer_str = main()
    Path(args.output).write_text(answer_str, encoding="utf-8")
