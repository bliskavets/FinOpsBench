import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

Creates a richer / noisier SQLite database than the original minimal version.
The augmented schema purposefully splits entities across multiple tables and
injects distracting information so that multi-hop reasoning is required to
arrive at the net-change-in-cash answer.

Schema (simplified ER-style)
---------------------------

    years
        year_id        INTEGER  PK
        fiscal_year    INTEGER  UNIQUE

    cf_categories
        category_id    INTEGER  PK
        name           TEXT     UNIQUE      -- full category description
        classification TEXT                 -- 'operating', 'investing', 'financing', 'other'

    annual_cash_flows
        year_id        INTEGER  FK -> years(year_id)
        category_id    INTEGER  FK -> cf_categories(category_id)
        amount_mm      REAL     -- signed, millions
        PRIMARY KEY(year_id, category_id)

    segment_cash_flows        -- purely a decoy table
        segment_id     INTEGER
        year_id        INTEGER
        category_id    INTEGER
        amount_mm      REAL
        PRIMARY KEY(segment_id, year_id, category_id)

Only the three *real* categories that matter for the final answer have values
matching the question narrative.  Everything else is noise.
"""

# ---------------------------------------------------------------------------
# Deterministic source data for the *relevant* rows
# ---------------------------------------------------------------------------

CATEGORIES_OF_INTEREST = {
    "net cash provided by operating activities": {
        "classification": "operating",
        2018: 1931.2,
        2019: 2310.2,
    },
    "net cash used for investing activities": {
        "classification": "investing",
        2018: -815.1,
        2019: -4579.6,
    },
    "net cash provided by ( used for ) financing activities": {
        "classification": "financing",
        2018: -755.1,
        2019: 1780.2,
    },
}

# Extra decoy categories (random numbers will be generated per year)
DECOY_CATEGORY_DESCRIPTORS = [
    ("capital expenditures", "investing"),
    ("dividend payments", "financing"),
    ("proceeds from asset sales", "investing"),
    ("foreign currency effect", "other"),
    ("tax payments", "operating"),
    ("changes in working capital", "operating"),
]

YEARS = [2017, 2018, 2019, 2020]  # create a bit of history / future

RNG = random.Random(42)  # deterministic noise

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS cf_categories (
            category_id    INTEGER PRIMARY KEY,
            name           TEXT    NOT NULL UNIQUE,
            classification TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS annual_cash_flows (
            year_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_mm   REAL    NOT NULL,
            PRIMARY KEY (year_id, category_id),
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (category_id) REFERENCES cf_categories(category_id)
        );

        CREATE TABLE IF NOT EXISTS segment_cash_flows (
            segment_id  INTEGER NOT NULL,
            year_id     INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_mm   REAL    NOT NULL,
            PRIMARY KEY (segment_id, year_id, category_id)
        );
        """
    )


def insert_years(cur: sqlite3.Cursor):
    cur.executemany(
        "INSERT INTO years (fiscal_year) VALUES (?) ON CONFLICT DO NOTHING;",
        [(yr,) for yr in YEARS],
    )


def insert_categories(cur: sqlite3.Cursor):
    # First the relevant ones
    rows = [
        (name, data["classification"]) for name, data in CATEGORIES_OF_INTEREST.items()
    ]
    # Then the decoys
    rows += DECOY_CATEGORY_DESCRIPTORS

    cur.executemany(
        "INSERT INTO cf_categories (name, classification) VALUES (?, ?) ON CONFLICT DO NOTHING;",
        rows,
    )


def year_id(cur: sqlite3.Cursor, fiscal_year: int) -> int:
    cur.execute("SELECT year_id FROM years WHERE fiscal_year = ?;", (fiscal_year,))
    return cur.fetchone()[0]


def category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT category_id FROM cf_categories WHERE lower(name) = lower(?);", (name,))
    return cur.fetchone()[0]


def insert_annual_cash_flows(cur: sqlite3.Cursor):
    rows = []
    # relevant categories with actual figures
    for cat_name, cat_info in CATEGORIES_OF_INTEREST.items():
        cat_id = category_id(cur, cat_name)
        for yr, amt in cat_info.items():
            if isinstance(yr, int):
                rows.append((year_id(cur, yr), cat_id, amt))

    # generate random decoys for every year / decoy category
    for cat_name, classification in DECOY_CATEGORY_DESCRIPTORS:
        cat_id = category_id(cur, cat_name)
        for yr in YEARS:
            # use deterministic noise in the range [-1500, 1500]
            amt = round(RNG.uniform(-1500, 1500), 1)
            rows.append((year_id(cur, yr), cat_id, amt))

    cur.executemany(
        "INSERT OR REPLACE INTO annual_cash_flows (year_id, category_id, amount_mm) VALUES (?,?,?);",
        rows,
    )


def insert_segment_cash_flows(cur: sqlite3.Cursor):
    # Generate completely irrelevant segment data to add noise
    segment_rows = []
    for segment_id in range(1, 4):
        for cat_name, _ in DECOY_CATEGORY_DESCRIPTORS:
            cat_id = category_id(cur, cat_name)
            for yr in YEARS:
                amt = round(RNG.uniform(-700, 700), 1)
                segment_rows.append((segment_id, year_id(cur, yr), cat_id, amt))
    cur.executemany(
        "INSERT OR REPLACE INTO segment_cash_flows (segment_id, year_id, category_id, amount_mm) VALUES (?,?,?,?);",
        segment_rows,
    )

# ---------------------------------------------------------------------------
# CLI entry‐point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    create_schema(cur)
    insert_years(cur)
    insert_categories(cur)
    insert_annual_cash_flows(cur)
    insert_segment_cash_flows(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()