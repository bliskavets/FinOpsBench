import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic DB Generator for the "factory stores" scenario
# ---------------------------------------------------------------------------
# The goal of the resulting database is to hold just enough information to
# compute the percentage of factory stores that are located in the Americas as
# of 2014-03-29. For the initial (non-augmented) environment we purposefully
# keep the schema lean: a single table with one row per geographic region.
# ---------------------------------------------------------------------------

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS factory_stores (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        region      TEXT NOT NULL,
        store_count INTEGER NOT NULL,
        as_of_date  TEXT NOT NULL
    );
    """
]

# Data derived from the scenario’s markdown table.
# NOTE: The value for the "total" region is stored as well, although it can also
# be recomputed by summing individual regions – keeping it mirrors the source
# material.
DATA_ROWS = [
    ("the americas", 150, "2014-03-29"),
    ("europe", 50, "2014-03-29"),
    ("asia (a)", 35, "2014-03-29"),
    ("total", 235, "2014-03-29"),
]


def build_database(db_path: Path) -> None:
    """Create the SQLite database at *db_path* and populate it with synthetic
    data that mirrors the factual numbers in the scenario.
    """
    # Ensure parent directory exists (especially important for test runners)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as con:
        cur = con.cursor()
        for stmt in SCHEMA_STATEMENTS:
            cur.execute(stmt)

        # Clean slate if script is re-run.
        cur.execute("DELETE FROM factory_stores;")

        cur.executemany(
            "INSERT INTO factory_stores (region, store_count, as_of_date) VALUES (?,?,?);",
            DATA_ROWS,
        )
        con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the factory stores scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the output SQLite DB file.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
