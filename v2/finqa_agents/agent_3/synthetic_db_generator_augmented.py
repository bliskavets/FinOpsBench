import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This file creates a *richer* SQLite database than the minimal one generated in
`synthetic_db_generator.py`.  The purpose of the augmented database is to make
an agent’s retrieval path longer (multiple hops) and to introduce potential
"distractor" data that is irrelevant to the final answer.

Schema
======
1. categories
   • id            INTEGER PRIMARY KEY
   • name          TEXT            -- unique (e.g. "available-for-sale investments")
   • classification TEXT           -- high-level bucket (asset, liability, etc.)

2. reports
   • id            INTEGER PRIMARY KEY
   • report_date   TEXT            -- ISO date (YYYY-MM-DD)
   • fiscal_year   INTEGER         -- convenience meta-data
   • quarter       INTEGER         -- 1–4 (based on calendar year)

3. balances
   • id            INTEGER PRIMARY KEY
   • report_id     INTEGER REFERENCES reports(id)
   • category_id   INTEGER REFERENCES categories(id)
   • amount_million REAL          -- value in millions of USD

Only a *subset* of the rows contained in the SEC filing are required to answer
our question, but we purposely add many additional rows (other categories and
other dates) to increase the search space.
"""

# ---------------------------------------------------------------------------
# Data definitions (all amounts are in USD millions)
# ---------------------------------------------------------------------------
CATEGORIES = [
    ("available-for-sale investments", "asset"),
    ("total cash and investments", "asset"),
    ("cash", "asset"),
    ("equity method investments", "asset"),
    ("loans receivable", "asset"),
    ("non-marketable cost method investments", "asset"),
    ("reverse repurchase agreements", "asset"),
    ("trading assets", "asset"),
    # Distractor categories (not needed for the answer)
    ("accounts receivable", "asset"),
    ("property, plant and equipment", "asset"),
    ("goodwill", "asset"),
    ("inventory", "asset"),
    ("long-term debt", "liability"),
]

# Statement dates that will be inserted (end-of-quarter and fiscal year-end)
REPORT_DATES = [
    "2011-12-31",
    "2012-03-31",
    "2012-06-30",
    "2012-09-29",
    "2012-12-29",  # <-- date relevant for the final answer
    "2013-03-30",
    "2013-06-29",
    "2013-09-28",
    "2013-12-28",  # <-- another real date from the narrative
]

# Two key categories contain *true* historical data for two specific dates
TRUE_VALUES = {
    # category_name: {date: amount, ...}
    "available-for-sale investments": {
        "2012-12-29": 14001,
        "2013-12-28": 18086,
    },
    "total cash and investments": {
        "2012-12-29": 26302,
        "2013-12-28": 31561,
    },
}

# For every other (category, date) combination that is *not* explicitly listed
# in TRUE_VALUES we populate a deterministic pseudo-value so that the database
# remains fully populated yet reproducible.

def deterministic_placeholder(category: str, date_iso: str) -> float:
    """Return a deterministic pseudo-random value based on inputs.

    The formula is arbitrary – it simply guarantees uniqueness and avoids the
    need for the `random` module (hence full reproducibility without seeding).
    """
    year = int(date_iso[:4])
    month = int(date_iso[5:7])
    day = int(date_iso[8:])

    # Simple hashed value: (sum of char codes) * (year % 100) + month*day
    base = sum(ord(c) for c in category) % 97  # keep it small-ish
    value = base * (year % 100) + month * day
    return float(500 + value)  # shift up so numbers look like financial magnitudes


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_db(db_path: Path):
    """Create (or overwrite) the SQLite database at *db_path*."""
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK enforcement for completeness
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            classification TEXT NOT NULL
        );

        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT UNIQUE NOT NULL,
            fiscal_year INTEGER NOT NULL,
            quarter INTEGER NOT NULL
        );

        CREATE TABLE balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate categories
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO categories (name, classification) VALUES (?, ?);",
        CATEGORIES,
    )

    # Map category name -> id for quick lookup
    cur.execute("SELECT id, name FROM categories;")
    category_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate reports
    # ------------------------------------------------------------------
    report_rows = []
    for date_iso in REPORT_DATES:
        year = int(date_iso[:4])
        month = int(date_iso[5:7])
        # Calendar quarter calculation (simple): 1-Jan, 4-Apr, 7-Jul, 10-Oct
        quarter = ((month - 1) // 3) + 1
        report_rows.append((date_iso, year, quarter))

    cur.executemany(
        "INSERT INTO reports (report_date, fiscal_year, quarter) VALUES (?, ?, ?);",
        report_rows,
    )

    # Map date -> id
    cur.execute("SELECT id, report_date FROM reports;")
    report_id_map = {date: rid for rid, date in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate balances
    # ------------------------------------------------------------------
    balance_rows = []
    for category, _classification in CATEGORIES:
        for date_iso in REPORT_DATES:
            if category in TRUE_VALUES and date_iso in TRUE_VALUES[category]:
                amount = TRUE_VALUES[category][date_iso]
            else:
                amount = deterministic_placeholder(category, date_iso)
            balance_rows.append(
                (
                    report_id_map[date_iso],
                    category_id_map[category],
                    amount,
                )
            )

    cur.executemany(
        "INSERT INTO balances (report_id, category_id, amount_million) VALUES (?, ?, ?);",
        balance_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Destination path for the augmented SQLite database",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic database created at {args.output.resolve()}")