import argparse
import sqlite3

"""
Synthetic DB Generator
======================
Creates a very small SQLite database that models the information needed to
answer the question:
    "what was the percent of the total assets acquired allocated to undeveloped land?"

Schema
------
1. acquisitions
   - acq_id          INTEGER PRIMARY KEY
   - acq_name        TEXT              -- descriptive name of the acquisition
   - total_assets    REAL              -- total assets acquired (in thousands USD)

2. asset_allocations
   - alloc_id        INTEGER PRIMARY KEY
   - acq_id          INTEGER           -- FK -> acquisitions(acq_id)
   - category        TEXT              -- asset category (e.g. "undeveloped land")
   - amount          REAL              -- amount allocated to the category (in thousands USD)

For this initial (non-augmented) environment we only insert a single acquisition –
Mark Winkler portfolio – and the allocations that appear in the table excerpt.
Only two numbers actually matter for the eventual answer: the amount allocated
to undeveloped land (154 300) and the total assets acquired (867 558).
However, we also insert the remaining rows from the original table to make the
database look a little more realistic.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK support
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            acq_id       INTEGER PRIMARY KEY,
            acq_name     TEXT NOT NULL,
            total_assets REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_allocations (
            alloc_id  INTEGER PRIMARY KEY,
            acq_id    INTEGER NOT NULL,
            category  TEXT NOT NULL,
            amount    REAL NOT NULL,
            FOREIGN KEY (acq_id) REFERENCES acquisitions(acq_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert data
    # ------------------------------------------------------------------
    # Only one acquisition is required for the current question.
    acq_id = 1
    acq_name = "Mark Winkler Portfolio"
    total_assets_acquired = 867_558  # values are taken from the scenario table

    cur.execute(
        "INSERT INTO acquisitions (acq_id, acq_name, total_assets) VALUES (?, ?, ?);",
        (acq_id, acq_name, total_assets_acquired),
    )

    # Now insert the asset allocation rows.  Amounts are in the same units
    # as the total_assets column (i.e. thousands USD).
    allocations = [
        ("operating rental properties", 602_011),
        ("undeveloped land", 154_300),
        ("other assets", 10_478),
        ("lease related intangible assets", 86_047),
        ("goodwill", 14_722),
    ]

    cur.executemany(
        "INSERT INTO asset_allocations (acq_id, category, amount) VALUES (?, ?, ?);",
        [(acq_id, cat, amt) for cat, amt in allocations],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()