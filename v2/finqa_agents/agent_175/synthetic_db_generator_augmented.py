import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic DB generator (augmented version – step 5)
This generator creates a more elaborate schema than the minimal one used in the
previous steps.  The goal is to keep the *true* information required to answer

    "What percentage of total consolidated revenues was the GFS segment in 2016?"

accessible, but hidden behind several indirections and mixed with additional
irrelevant data that can potentially mis-lead an autonomous agent that explores
freely.

Schema
------
1. segments
   id          INTEGER PK
   code        TEXT    unique, lower-cased identifier such as "gfs"
   name        TEXT    human-readable long name (e.g. "Global Financial Solutions")
   description TEXT    arbitrary lorem ipsum

2. revenues
   segment_id  INTEGER FK -> segments.id
   fiscal_year INTEGER
   amount      REAL    revenue amount *in millions*  (same ground-truth numbers)

3. fx_rates            (noise – never used in the gold plan)
   year        INTEGER
   currency    TEXT   (e.g. "EUR")
   rate_to_usd REAL

4. regional_revenues   (noise – never used)
   id          INTEGER PK
   region      TEXT
   segment_id  INTEGER FK -> segments.id
   fiscal_year INTEGER
   amount      REAL

Only the rows in (segments, revenues) concerning GFS and Total Consolidated
Revenues for 2016 are strictly necessary, but we also inject random distractor
rows that are irrelevant for the final answer so that the search space the
agent sees is larger.
"""

# ---------------------------------------------------------------------------
# Ground-truth data (sourced from the original table in the prompt)
# ---------------------------------------------------------------------------
GROUND_TRUTH_SEGMENTS = [
    ("ifs", "Integrated Financial Solutions"),
    ("gfs", "Global Financial Solutions"),
    ("corporate and other", "Corporate & Other"),
    ("total consolidated revenues", "Total Consolidated Revenues"),
]

GROUND_TRUTH_REVENUES = [
    # format: (segment_code, year, amount)
    ("ifs", 2017, 4630),
    ("gfs", 2017, 4138),
    ("corporate and other", 2017, 355),
    ("total consolidated revenues", 2017, 9123),
    ("ifs", 2016, 4525),
    ("gfs", 2016, 4250),
    ("corporate and other", 2016, 466),
    ("total consolidated revenues", 2016, 9241),
    ("ifs", 2015, 3809),
    ("gfs", 2015, 2361),
    ("corporate and other", 2015, 426),
    ("total consolidated revenues", 2015, 6596),
]

# ---------------------------------------------------------------------------
# Helper – generate some random noisy data so the DB looks more realistic
# ---------------------------------------------------------------------------

EXTRA_SEGMENT_CODES = [f"segment_{i}" for i in range(1, 8)]  # 7 extra segments
YEARS = [2015, 2016, 2017]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS regional_revenues;
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS revenues;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT
        );

        CREATE TABLE revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE fx_rates (
            year INTEGER,
            currency TEXT,
            rate_to_usd REAL,
            PRIMARY KEY (year, currency)
        );

        CREATE TABLE regional_revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            segment_id INTEGER,
            fiscal_year INTEGER,
            amount REAL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def insert_ground_truth(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert segments
    for code, name in GROUND_TRUTH_SEGMENTS:
        cur.execute(
            "INSERT INTO segments (code, name, description) VALUES (?,?,?)",
            (code, name, f"Synthetic description for {name}"),
        )

    # Insert revenues
    for code, year, amount in GROUND_TRUTH_REVENUES:
        # fetch segment_id
        cur.execute("SELECT id FROM segments WHERE code = ?", (code,))
        seg_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO revenues (segment_id, fiscal_year, amount) VALUES (?,?,?)",
            (seg_id, year, amount),
        )

    conn.commit()


def insert_noise(conn: sqlite3.Connection, seed: int = 42):
    random.seed(seed)
    cur = conn.cursor()

    # Create extra segments that are not relevant
    for code in EXTRA_SEGMENT_CODES:
        cur.execute(
            "INSERT INTO segments (code, name, description) VALUES (?,?,?)",
            (code, code.replace("_", " ").title(), "Irrelevant extra segment"),
        )

    # Add random revenues for those segments (amounts between 100 and 9,000)
    cur.execute("SELECT id, code FROM segments WHERE code LIKE 'segment_%'")
    for seg_id, _ in cur.fetchall():
        for y in YEARS:
            amount = random.randint(100, 9000)
            cur.execute(
                "INSERT INTO revenues (segment_id, fiscal_year, amount) VALUES (?,?,?)",
                (seg_id, y, amount),
            )

    # FX rates for flavour
    currencies = ["EUR", "GBP", "JPY"]
    for y in YEARS:
        for c in currencies:
            rate = round(random.uniform(0.5, 1.5), 4)
            cur.execute(
                "INSERT INTO fx_rates (year, currency, rate_to_usd) VALUES (?,?,?)",
                (y, c, rate),
            )

    # Regional revenues (completely irrelevant)
    regions = ["EMEA", "APAC", "AMER"]
    cur.execute("SELECT id FROM segments ORDER BY id")
    segment_ids = [row[0] for row in cur.fetchall()]
    for seg_id in segment_ids:
        for y in YEARS:
            for reg in regions:
                amount = random.randint(50, 3000)
                cur.execute(
                    "INSERT INTO regional_revenues (region, segment_id, fiscal_year, amount) VALUES (?,?,?,?)",
                    (reg, seg_id, y, amount),
                )

    conn.commit()


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    insert_ground_truth(conn)
    insert_noise(conn)
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic DB created at {db_path}")


if __name__ == "__main__":
    main()