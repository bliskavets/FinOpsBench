import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* synthetic SQLite database than the minimal one
produced in step-2.  The schema is still small enough to inspect manually, but
it contains additional tables, extra companies, many more tax-related
categories and plenty of irrelevant data so that an agent must navigate a
longer reasoning chain to obtain the numbers needed for the question.

Schema overview
===============

companies(id INTEGER PK, ticker TEXT UNIQUE, name TEXT)
    Four companies are inserted (PPG plus three distractors).

categories(id INTEGER PK, description TEXT UNIQUE)
    Three categories are inserted; only **category #1** is relevant to the
    task ("interest and penalties on unrecognized tax benefits").

tax_liabilities(
    company_id  INTEGER,   -- FK → companies.id
    category_id INTEGER,   -- FK → categories.id
    year        INTEGER,
    amount_millions REAL,
    PRIMARY KEY (company_id, category_id, year)
)
    Holds yearly liability figures for many (company, category) pairs.  For
    PPG & category #1 we insert rows only for 2011-2013 so that the arithmetic
    mean over 2001-2013 remains **11.3** ( (15+10+9)/3 ).  For all other
    companies *and* for other tax categories we sprinkle random numbers across
    the 2000-2015 time span to serve as "noise" and potential traps.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"
RNG = random.Random(42)  # deterministic fake data

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _remove_existing(db_path: str):
    """If a file already exists at *db_path* delete it so that we always start
    from a clean slate."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _create_schema(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE companies (
            id     INTEGER PRIMARY KEY,
            ticker TEXT UNIQUE NOT NULL,
            name   TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE categories (
            id          INTEGER PRIMARY KEY,
            description TEXT UNIQUE NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE tax_liabilities (
            company_id      INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            PRIMARY KEY (company_id, category_id, year),
            FOREIGN KEY (company_id)  REFERENCES companies(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor):
    # Companies (id is assigned explicitly for clarity)
    companies: List[Tuple[int, str, str]] = [
        (1, "PPG",  "PPG Industries Inc."),
        (2, "AAPL", "Apple Inc."),
        (3, "GOOG", "Alphabet Inc."),
        (4, "XOM",  "Exxon Mobil Corporation"),
    ]
    cur.executemany("INSERT INTO companies VALUES (?,?,?)", companies)

    # Tax liability categories
    categories: List[Tuple[int, str]] = [
        (1, "interest and penalties on unrecognized tax benefits"),
        (2, "income tax expense"),
        (3, "deferred tax liability"),
    ]
    cur.executemany("INSERT INTO categories VALUES (?,?)", categories)


def _populate_noise_data(cur: sqlite3.Cursor):
    """Insert plenty of irrelevant rows to make the DB far less trivial."""
    # Helper to fetch FK ids
    cur.execute("SELECT id, ticker FROM companies")
    company_map = {ticker: cid for cid, ticker in cur.fetchall()}
    cur.execute("SELECT id, description FROM categories")
    cat_map = {desc: cid for cid, desc in cur.fetchall()}

    rows: List[Tuple[int, int, int, float]] = []

    # --------------------------------------------------
    # 1. Relevant numbers for PPG, category #1, *only* 2011-2013.
    # --------------------------------------------------
    ppg_id = company_map["PPG"]
    interest_cat_id = cat_map[
        "interest and penalties on unrecognized tax benefits"
    ]
    rows.extend(
        [
            (ppg_id, interest_cat_id, 2011, 15.0),
            (ppg_id, interest_cat_id, 2012, 10.0),
            (ppg_id, interest_cat_id, 2013, 9.0),
        ]
    )

    # --------------------------------------------------
    # 2. Random liabilities for:
    #    • PPG, other categories
    #    • Other companies, all categories (including category #1!)
    # --------------------------------------------------
    for ticker, cid in company_map.items():
        for cat_desc, cat_id in cat_map.items():
            # Skip the *relevant* (PPG, category #1) combination—we already
            # inserted the definitive data above.
            if ticker == "PPG" and cat_id == interest_cat_id:
                continue

            for yr in range(2000, 2016):
                # Populate approximately 80 % of the years to simulate sparse
                # accounting disclosures.
                if RNG.random() < 0.80:
                    amount = round(RNG.uniform(5.0, 40.0), 1)
                    rows.append((cid, cat_id, yr, amount))

    cur.executemany(
        "INSERT INTO tax_liabilities (company_id, category_id, year, amount_millions) VALUES (?,?,?,?)",
        rows,
    )


def create_augmented_database(db_path: str):
    _remove_existing(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_reference_data(cur)
    _populate_noise_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the task."
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Where to store the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic finance DB created at: {args.output}")