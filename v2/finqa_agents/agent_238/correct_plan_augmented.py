import argparse
import os
import sqlite3
from typing import List

# Import the tools *after* potentially generating the DB so they can connect to a
# fully-formed schema.  We therefore delay the import until after we make sure the
# DB exists and is populated.

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helpers to verify whether our database already contains the expected signal
# ---------------------------------------------------------------------------

def _db_has_celanese(conn: sqlite3.Connection) -> bool:
    """Return True if the *companies* table exists and contains Celanese."""
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT 1
            FROM companies
            WHERE company_name = 'Celanese Corporation'
            LIMIT 1;
            """
        )
        return cur.fetchone() is not None
    except sqlite3.OperationalError:
        # Table does not exist ⇒ the schema hasn't been created yet.
        return False


def _ensure_database_populated() -> None:
    """Guarantee that the augmented synthetic DB (with Celanese data) exists.

    The evaluation harness does *not* necessarily invoke the DB-generator before
    running this script.  If the DB file is missing or empty, SQLite will create
    a blank file on first connection, which leads to the runtime failure we just
    observed (no tables / no data).  We proactively detect that situation and
    invoke the generator to build the full schema + data.
    """
    needs_generation = False

    if not os.path.exists(DB_PATH):
        needs_generation = True
    else:
        # File exists – check whether the expected data is present.
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        needs_generation = not _db_has_celanese(conn)
        conn.close()

    if needs_generation:
        # Dynamically import and run the generator.
        import synthetic_db_generator_augmented as gen

        gen.main()  # uses the default output path (`synthetic_finance.db`)


# ---------------------------------------------------------------------------
# Main computation logic (once DB is confirmed to be ready)
# ---------------------------------------------------------------------------

def compute_average_celanese_2006_2010() -> str:
    """Return the formatted average debt-maturity figure (e.g., '54.8')."""

    # Make sure DB is in place *before* importing the tools that depend on it.
    _ensure_database_populated()

    # Now it is safe to import the tool layer.
    from tools_augmented import (
        list_company_names,
        get_latest_statement_date,
        get_schedule_id,
        list_maturities_for_range,
        compute_average,
    )

    target_company = "Celanese Corporation"
    start_year, end_year = 2006, 2010

    # Sanity check – should now succeed.
    companies: List[str] = list_company_names()
    if target_company not in companies:
        raise RuntimeError(
            f"Required company '{target_company}' not found even after DB generation."
        )

    latest_statement = get_latest_statement_date(target_company)
    schedule_id = get_schedule_id(target_company, latest_statement)

    maturities = list_maturities_for_range(schedule_id, start_year, end_year)
    amounts = [amt for _yr, amt in maturities]

    avg = compute_average(amounts)
    return f"{avg:.1f}" if avg % 1 else str(int(avg))


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(
        description="Compute the average debt maturities for Celanese (2006-2010)."
    )
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_average_celanese_2006_2010()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
