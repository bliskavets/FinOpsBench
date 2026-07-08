import argparse
import sqlite3
from pathlib import Path

"""
This script generates a minimal SQLite database that contains exactly the
pieces of information needed to compute the value of the non-vested
performance-based RSUs at 31-Dec-2009.

The core table "performance_rsu_status" mirrors the disclosure table from the
scenario.  Each record represents a line in that table.  For realism and for
future extension we also include the other rows (e.g., 2008 balance, grants,
vests, forfeitures), but only one of them – the 31-Dec-2009 non-vested line –
will be required to answer the question.

Schema:
    performance_rsu_status (
        id              INTEGER PRIMARY KEY,
        row_label       TEXT,        -- e.g. "nonvested", "granted" …
        as_of_date      TEXT,        -- ISO date or NULL for non point-in-time rows
        units_thousands REAL,        -- number of units, already in thousands
        fair_value      REAL         -- US$ per unit
    )

To keep the environment deterministic the script inserts hard-coded rows.
"""

def create_connection(db_file: Path):
    conn = sqlite3.connect(db_file)
    # Make rows behave like dicts (optional quality-of-life for tools)
    conn.row_factory = sqlite3.Row
    return conn


def generate_db(output: Path):
    conn = create_connection(output)
    cur = conn.cursor()

    # 1. Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_rsu_status (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            row_label       TEXT NOT NULL,
            as_of_date      TEXT,                -- use ISO-8601 dates
            units_thousands REAL NOT NULL,
            fair_value      REAL NOT NULL
        );
        """
    )

    # 2. Insert rows replicating the scenario table
    rows = [
        ("nonvested", "2008-12-31", 1188.0, 19.65),
        ("granted",    NULL := None,         420.0, 38.16),
        ("vested",     None,                -79.0, 21.30),
        ("forfeited",  None,               -114.0, 17.28),
        ("nonvested", "2009-12-31", 1415.0, 25.24),
    ]
    cur.executemany(
        """INSERT INTO performance_rsu_status
               (row_label, as_of_date, units_thousands, fair_value)
               VALUES (?, ?, ?, ?);""",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="File path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    args.output.parent.mkdir(parents=True, exist_ok=True)

    generate_db(args.output)


if __name__ == "__main__":
    main()
