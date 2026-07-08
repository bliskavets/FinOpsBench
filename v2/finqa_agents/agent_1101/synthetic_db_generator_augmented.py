import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer, more granular SQLite database than the basic version.  
The schema splits information across multiple inter-related tables to force
multi-hop reasoning.

Schema
======
1. subsidiaries
   - subsidiary_id  INTEGER PRIMARY KEY
   - name           TEXT UNIQUE
   - ownership_pct  REAL               -- % of economic ownership (as of 2000)

2. income_statements
   - subsidiary_id  INTEGER  (FK -> subsidiaries)
   - year           INTEGER
   - revenues       REAL               -- in millions USD
   - operating_income REAL             -- filler / distractor column
   - net_income       REAL             -- filler / distractor column
   PRIMARY KEY (subsidiary_id, year)

3. balance_sheets
   - subsidiary_id  INTEGER  (FK -> subsidiaries)
   - year           INTEGER
   - shareholders_equity   REAL        -- in millions USD
   - current_assets        REAL        -- filler / distractor column
   - noncurrent_assets     REAL        -- filler / distractor column
   - current_liabilities   REAL        -- filler / distractor column
   - noncurrent_liabilities REAL       -- filler / distractor column
   PRIMARY KEY (subsidiary_id, year)

4. risk_ratings  (pure distraction)
   - subsidiary_id INTEGER
   - year          INTEGER
   - rating        TEXT  -- e.g. "AAA", "BBB-", etc.

The numbers for 2000 are crafted so that, when *only* subsidiaries with
ownership_pct < 50 are aggregated, total revenues = 6,241 and total equity =
6,206.  That preserves the answer $1.01 to the primary question.

All other years & extra subsidiaries contain randomly generated numbers that
are not needed to answer the question and are intended to provide additional
noise.
"""

# ---------------------------------------------------------------------------
# Hard-coded core data (the only data actually required for the target answer)
# ---------------------------------------------------------------------------

SUBSIDIARIES_CORE: List[Tuple[str, float]] = [
    ("Eletropaulo", 49.6),
    ("Light", 21.14),
    ("Songas Limited", 49.0),
    ("Brazil Telecom", 15.0),
    ("SomeLargeCo", 60.0),         # >50% owned – should be excluded
    ("Random Holdings", 80.0),     # >50% owned – noise
]

# Values keyed by (subsidiary_name, year)  ->  (revenues, shareholders_equity)
CORE_FINANCIALS_2000: Dict[str, Tuple[float, float]] = {
    "Eletropaulo": (2500, 2400),
    "Light": (1500, 1450),
    "Songas Limited": (800, 400),
    "Brazil Telecom": (1441, 1956),
    "SomeLargeCo": (5000, 3000),
    "Random Holdings": (3200, 2200),
}

YEARS_EXTRA = [1999, 1998]  # for noise only

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def random_financials() -> Tuple[float, float]:
    """Return a pair of pseudo-random (revenues, equity) numbers for noise rows."""
    rev = random.randint(500, 7000)
    eq = random.randint(300, 4000)
    return float(rev), float(eq)


def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS risk_ratings;
        DROP TABLE IF EXISTS balance_sheets;
        DROP TABLE IF EXISTS income_statements;
        DROP TABLE IF EXISTS subsidiaries;
        
        CREATE TABLE subsidiaries (
            subsidiary_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            ownership_pct   REAL NOT NULL
        );

        CREATE TABLE income_statements (
            subsidiary_id    INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            revenues         REAL,
            operating_income REAL,
            net_income       REAL,
            PRIMARY KEY (subsidiary_id, year),
            FOREIGN KEY (subsidiary_id) REFERENCES subsidiaries(subsidiary_id)
        );

        CREATE TABLE balance_sheets (
            subsidiary_id          INTEGER NOT NULL,
            year                   INTEGER NOT NULL,
            shareholders_equity    REAL,
            current_assets         REAL,
            noncurrent_assets      REAL,
            current_liabilities    REAL,
            noncurrent_liabilities REAL,
            PRIMARY KEY (subsidiary_id, year),
            FOREIGN KEY (subsidiary_id) REFERENCES subsidiaries(subsidiary_id)
        );

        CREATE TABLE risk_ratings (
            subsidiary_id INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            rating        TEXT,
            PRIMARY KEY (subsidiary_id, year),
            FOREIGN KEY (subsidiary_id) REFERENCES subsidiaries(subsidiary_id)
        );
        """
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert subsidiaries and keep a mapping name -> id
    sub_id_map: Dict[str, int] = {}
    for name, pct in SUBSIDIARIES_CORE:
        cur.execute("INSERT INTO subsidiaries (name, ownership_pct) VALUES (?, ?)", (name, pct))
        sub_id_map[name] = cur.lastrowid

    # Insert 2000 core financials (crafted numbers)
    for sub_name, (rev, eq) in CORE_FINANCIALS_2000.items():
        sid = sub_id_map[sub_name]
        # income statement
        cur.execute(
            """
            INSERT INTO income_statements (subsidiary_id, year, revenues, operating_income, net_income)
            VALUES (?, 2000, ?, ?, ?)
            """,
            (sid, rev, rev * 0.25, rev * 0.15),
        )
        # balance sheet
        cur.execute(
            """
            INSERT INTO balance_sheets (
                subsidiary_id, year, shareholders_equity, current_assets,
                noncurrent_assets, current_liabilities, noncurrent_liabilities)
            VALUES (?, 2000, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                eq,
                eq * 0.7,
                eq * 1.4,
                eq * 0.3,
                eq * 0.6,
            ),
        )
        # risk rating – pure distraction
        rating = random.choice(["AAA", "AA", "A", "BBB", "BB", "B"])
        cur.execute(
            "INSERT INTO risk_ratings (subsidiary_id, year, rating) VALUES (?, 2000, ?)",
            (sid, rating),
        )

    # Insert noisy data for additional years
    for year in YEARS_EXTRA:
        for sub_name in sub_id_map.keys():
            sid = sub_id_map[sub_name]
            rev, eq = random_financials()
            cur.execute(
                """
                INSERT OR IGNORE INTO income_statements (subsidiary_id, year, revenues, operating_income, net_income)
                VALUES (?, ?, ?, ?, ?)
                """,
                (sid, year, rev, rev * 0.18, rev * 0.1),
            )
            cur.execute(
                """
                INSERT OR IGNORE INTO balance_sheets (
                    subsidiary_id, year, shareholders_equity, current_assets,
                    noncurrent_assets, current_liabilities, noncurrent_liabilities)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sid,
                    year,
                    eq,
                    eq * 0.8,
                    eq * 1.2,
                    eq * 0.25,
                    eq * 0.55,
                ),
            )
            # risk rating
            cur.execute(
                "INSERT OR IGNORE INTO risk_ratings (subsidiary_id, year, rating) VALUES (?, ?, ?)",
                (sid, year, random.choice(["AAA", "AA", "A", "BBB", "BB", "B"])),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    create_schema(conn.cursor())
    populate_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # start fresh on each run

    create_augmented_db(db_file)
    print(f"Augmented synthetic database created at: {db_file.resolve()}")


if __name__ == "__main__":
    main()
