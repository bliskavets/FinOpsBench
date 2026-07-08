#!/usr/bin/env python3
"""
synthetic_db_generator.py

Create a minimal SQLite database that contains the information required to
answer the question:
    "what is the ratio of the professional fees to the other fees?"

The database is intentionally simple for the *initial* version of the
environment.  It contains a single table – `reorganization_items` – holding the
various components of American Airlines' 2013 reorganisation items together
with their dollar amounts.

NOTE: A more elaborate, noise-filled version will be produced later in
`synthetic_db_generator_augmented.py`.
"""

import argparse
import sqlite3
from pathlib import Path


# ---------------------------------------------------------------------------
# Static data mirroring the figures in the prompt.
# ---------------------------------------------------------------------------
ITEM_ROWS = [
    ("labor-related deemed claim", 1733.0),
    (
        "aircraft and facility financing renegotiations and rejections",
        320.0,
    ),
    ("fair value of conversion discount", 218.0),
    ("professional fees", 199.0),
    ("other", 170.0),
    ("total reorganization items net", 2640.0),
]


def build_database(db_path: Path) -> None:
    """Create the SQLite DB file and populate it with the required rows."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema: id (PK), item label, amount (millions of dollars)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reorganization_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Insert the rows.
    cur.executemany(
        "INSERT INTO reorganization_items (item_name, amount_millions) VALUES (?, ?);",
        ITEM_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists.
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
