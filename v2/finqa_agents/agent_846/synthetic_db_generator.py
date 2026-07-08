#!/usr/bin/env python3
"""
synthetic_db_generator.py

Creates a minimal SQLite database that contains the information necessary to
answer the question:

For pension expense, does a .5% (0.5%) decrease in discount rate have a greater
impact than a .5% (0.5%) decrease in expected long-term return on assets?

The database is written to the path supplied via the --output argument (default
"synthetic_finance.db").  It contains a single table, assumption_impacts, whose
rows mirror the small sensitivity analysis table embedded in the scenario
text.  Each row holds the textual description of the assumption change and the
corresponding impact on 2015 pension expense (in millions of USD).

Schema:
    assumption_impacts(
        id                  INTEGER PRIMARY KEY,
        change_description  TEXT    NOT NULL,
        impact_millions     REAL    NOT NULL
    )
"""

import argparse
import sqlite3
from pathlib import Path


# ---------------------------------------------------------------------------
# Hard-coded data derived from the scenario
# ---------------------------------------------------------------------------
# We include exactly the rows needed for the current question.
ASSUMPTION_ROWS = [
    {
        "change_description": ".5% decrease in discount rate",
        "impact_millions": 18.0,
    },
    {
        "change_description": ".5% decrease in expected long-term return on assets",
        "impact_millions": 22.0,
    },
    {
        "change_description": ".5% increase in compensation rate",
        "impact_millions": 2.0,
    },
]


# ---------------------------------------------------------------------------
# Main script
# ---------------------------------------------------------------------------

def create_db(path: Path):
    """Create the SQLite database at *path* and populate it."""
    if path.exists():
        path.unlink()  # overwrite any pre-existing file to keep things clean

    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE assumption_impacts (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            change_description TEXT UNIQUE NOT NULL,
            impact_millions    REAL        NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        """
        INSERT INTO assumption_impacts (change_description, impact_millions)
        VALUES (:change_description, :impact_millions);
        """,
        ASSUMPTION_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
    print(f"Synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
