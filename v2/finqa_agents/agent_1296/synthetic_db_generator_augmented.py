import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Database Generator
--------------------------------------
This script creates a richer SQLite database than the minimal one generated in
`synthetic_db_generator.py`.  The schema is normalised and split across three
related tables so that an agent must perform multiple joins (or call multiple
high-level tools) to reach the final data that answers the question.

Schema
======
1. categories
   - id          INTEGER  primary key
   - name        TEXT     unique, not null

2. obligation_summaries
   Represents the high-level total contractual obligation for a specific
   category & fiscal year (e.g., *long-term debt 2011 – total USD 9,276*).
   - id           INTEGER  primary key
   - fiscal_year  INTEGER  not null
   - category_id  INTEGER  not null  → categories(id)
   - total        REAL     not null  (amount in millions)

3. obligation_breakdowns
   Stores period-specific amounts that roll-up to a single
   obligation_summaries row.  Each summary therefore has four breakdown rows.
   - id           INTEGER  primary key
   - summary_id   INTEGER  not null  → obligation_summaries(id)
   - period_code  TEXT     not null  (LT1, Y1_3, Y4_5, GT5)
   - amount       REAL     not null  (amount in millions)

Extra Distractor Data
=====================
• Multiple fiscal years (2010–2013)
• Extra categories ("short-term borrowings", "derivative liabilities")
• A second currency version of 2011 long-term debt (fictional data) to tempt an
  agent into picking the wrong record if they ignore the currency hint.

Yet the correct path to the answer still exists:
    1. Resolve category name → id (categories table)
    2. Look up 2011 summary (obligation_summaries)
    3. Retrieve breakdown row where period_code == 'LT1'
    4. Compute (LT1 / total) * 100
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

CATEGORY_NAMES = [
    "long-term debt",
    "operating leases",
    "capital lease obligations",
    "total contractual cash obligations",
    "short-term borrowings",
    "derivative liabilities",
]

# (fiscal_year, category_name) → (total, LT1, Y1_3, Y4_5, GT5)
SUMMARY_DATA = {
    (2011, "long-term debt"): (9276.0, 1973.0, 1169.0, 1944.0, 4190.0),
    (2010, "long-term debt"): (9500.0, 1500.0, 1600.0, 2000.0, 4400.0),  # fabricated
    (2012, "long-term debt"): (9100.0, 1800.0, 1200.0, 1900.0, 4200.0),  # fabricated
    (2011, "operating leases"): (1129.0, 237.0, 389.0, 228.0, 275.0),
    (2011, "capital lease obligations"): (989.0, 68.0, 136.0, 138.0, 647.0),
    # Distractor categories with arbitrary numbers
    (2011, "short-term borrowings"): (3000.0, 3000.0, 0.0, 0.0, 0.0),
    (2011, "derivative liabilities"): (500.0, 120.0, 130.0, 110.0, 140.0),
    # Duplicate – same category & year but "CAD" currency tag to mislead
    (2011, "long-term debt (CAD)"): (12000.0, 2500.0, 2000.0, 2500.0, 5000.0),
}

PERIOD_CODES = [
    ("LT1", "less than 1 year"),
    ("Y1_3", "1-3 years"),
    ("Y4_5", "4-5 years"),
    ("GT5", "over 5 years"),
]


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_db(path: str):
    db_file = Path(path)
    if db_file.exists():
        db_file.unlink()  # start from scratch for idempotency

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign key constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE obligation_summaries (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            total        REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE obligation_breakdowns (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            summary_id  INTEGER NOT NULL,
            period_code TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (summary_id) REFERENCES obligation_summaries(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert categories
    # ------------------------------------------------------------------
    for name in CATEGORY_NAMES + ["long-term debt (CAD)"]:
        cur.execute("INSERT INTO categories(name) VALUES (?)", (name,))

    # Helper: fetch category_id quickly
    cur.execute("SELECT id, name FROM categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert summary & breakdown data
    # ------------------------------------------------------------------
    for (yr, cat_name), values in SUMMARY_DATA.items():
        total, lt1, y1_3, y4_5, gt5 = values
        cat_id = cat_map[cat_name]
        cur.execute(
            """
            INSERT INTO obligation_summaries (fiscal_year, category_id, total)
            VALUES (?, ?, ?)
            """,
            (yr, cat_id, total),
        )
        summary_id = cur.lastrowid

        # Insert four breakdown rows
        breakdown_values = [
            (summary_id, "LT1", lt1),
            (summary_id, "Y1_3", y1_3),
            (summary_id, "Y4_5", y4_5),
            (summary_id, "GT5", gt5),
        ]
        cur.executemany(
            "INSERT INTO obligation_breakdowns (summary_id, period_code, amount) VALUES (?, ?, ?);",
            breakdown_values,
        )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at {path}")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
