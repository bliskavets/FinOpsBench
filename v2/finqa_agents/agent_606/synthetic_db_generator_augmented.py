import argparse
import sqlite3
import random

"""
Augmented synthetic database generator
=====================================

Compared with the minimal version, the schema now mimics a more realistic
financial-reporting warehouse.  Key facts needed to answer the task are still
present (non-interest income for 2008 and 2009) but they are *hidden* behind
an additional indirection layer (a categories lookup table) and surrounded by
many irrelevant facts intended to confuse a naïve agent.

Schema
------
1. categories
       category_id   INTEGER PRIMARY KEY
       name          TEXT UNIQUE                 -- e.g. "Noninterest Income"

2. financials
       year          INTEGER                     -- fiscal year
       category_id   INTEGER                     -- FK -> categories.category_id
       value_billion REAL                        -- amount expressed in billions

       PRIMARY KEY (year, category_id)

3. footnotes  (completely irrelevant to the question – pure noise)
       note_id       INTEGER PRIMARY KEY AUTOINCREMENT
       year          INTEGER
       text          TEXT

Data generation
---------------
*   The two essential rows (category = "Noninterest Income", years 2008 & 2009)
    contain the exact figures 2.4 and 7.1, respectively.
*   Additional categories ("Interest Income", "Interest Expense", etc.) and
    multiple years (2006-2012) are inserted with randomly-generated numbers to
    increase the search space.
*   Numerous meaningless footnotes are populated to enlarge the database even
    further.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financials (
            year          INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            value_billion REAL    NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        CREATE TABLE IF NOT EXISTS footnotes (
            note_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER,
            text    TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate categories
    # ------------------------------------------------------------------
    categories = [
        "Interest Income",
        "Interest Expense",
        "Net Interest Income",
        "Noninterest Income",           # <–– the one we actually need
        "Noninterest Expense",
        "Provision for Credit Losses",
        "Net Income"
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO categories (category_id, name) VALUES (?, ?);",
        [(idx + 1, name) for idx, name in enumerate(categories)]
    )

    # Helper to look up a category_id quickly
    cur.execute("SELECT category_id, name FROM categories;")
    cat_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate financials  (years 2006-2012 for extra noise)
    # ------------------------------------------------------------------
    years = list(range(2006, 2013))

    rows = []
    random.seed(42)
    for year in years:
        for cat in categories:
            # Specific deterministic values for the *needed* facts
            if cat == "Noninterest Income" and year in (2008, 2009):
                value = 2.4 if year == 2008 else 7.1
            else:
                # generate some plausible but irrelevant random numbers
                value = round(random.uniform(0.5, 15.0), 2)
            rows.append((year, cat_id_map[cat], value))

    cur.executemany(
        "INSERT OR REPLACE INTO financials (year, category_id, value_billion) VALUES (?, ?, ?);",
        rows,
    )

    # ------------------------------------------------------------------
    # Populate footnotes with dummy text (pure distraction)
    # ------------------------------------------------------------------
    lorem = (
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod "+
        "tempor incididunt ut labore et dolore magna aliqua. "
    )
    footnote_rows = [
        (year, f"{lorem} Reference data for year {year}.") for year in years for _ in range(3)
    ]
    cur.executemany(
        "INSERT INTO footnotes (year, text) VALUES (?, ?);",
        footnote_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
