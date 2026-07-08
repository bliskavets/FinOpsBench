import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic database generator (augmented / harder version)
# --------------------------------------------------------------------------------------
# In this augmented version we normalise the disclosure table into multiple tables and
# add a handful of distractor data sets so that an agent needs several hops (joins) to
# reach the relevant numbers.
#
# Schema
# ======
# 1. years
#    id    INTEGER  PRIMARY KEY
#    year  INTEGER  UNIQUE            -- calendar year (e.g., 2012)
#
# 2. benefit_categories
#    id         INTEGER PRIMARY KEY
#    category   TEXT     UNIQUE       -- e.g. "benefit payments", "expected subsidy receipts"
#
# 3. benefit_data
#    id             INTEGER PRIMARY KEY
#    year_id        INTEGER NOT NULL REFERENCES years(id)
#    category_id    INTEGER NOT NULL REFERENCES benefit_categories(id)
#    amount         REAL    NOT NULL           -- stored in thousands, as in the disclosure
#    UNIQUE(year_id, category_id)
#
# 4. other_financials          -- a distractor table to increase search space
#    id          INTEGER PRIMARY KEY
#    year_id     INTEGER NOT NULL REFERENCES years(id)
#    metric      TEXT    NOT NULL
#    amount      REAL    NOT NULL
#    UNIQUE(year_id, metric)
#
# Populated data correspond exactly to the numbers from the original disclosure for
# the three categories. In addition, we insert a handful of irrelevant metrics in the
# other_financials table.
# --------------------------------------------------------------------------------------

BENEFIT_PAYMENT_ROWS = [
    (2010, 2714.0, 71.0, 2643.0),
    (2011, 3028.0, 91.0, 2937.0),
    (2012, 3369.0, 111.0, 3258.0),
    (2013, 3660.0, 134.0, 3526.0),
    (2014, 4019.0, 151.0, 3868.0),
    # The weird disclosure line "2015 2013 2019" is interpreted as 2015.
    (2015, 22686.0, 1071.0, 21615.0),
]

DISTRACTOR_FIN_METRICS = [
    ("total_assets", [500000, 520000, 540000, 560000, 590000, 610000]),
    ("total_liabilities", [200000, 210000, 215000, 230000, 240000, 250000]),
    ("gross_margin", [65.2, 66.1, 64.9, 65.4, 66.0, 65.8]),
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Enable foreign-keys just in case (SQLite off by default) – helpful for debugging.
    cur.execute("PRAGMA foreign_keys = ON;")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id    INTEGER PRIMARY KEY,
            year  INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_categories (
            id        INTEGER PRIMARY KEY,
            category  TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_data (
            id           INTEGER PRIMARY KEY,
            year_id      INTEGER NOT NULL REFERENCES years(id),
            category_id  INTEGER NOT NULL REFERENCES benefit_categories(id),
            amount       REAL    NOT NULL,
            UNIQUE(year_id, category_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_financials (
            id        INTEGER PRIMARY KEY,
            year_id   INTEGER NOT NULL REFERENCES years(id),
            metric    TEXT    NOT NULL,
            amount    REAL    NOT NULL,
            UNIQUE(year_id, metric)
        );
        """
    )

    conn.commit()


def populate_reference_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert years first and map to ids
    years = sorted({row[0] for row in BENEFIT_PAYMENT_ROWS})
    cur.executemany("INSERT OR IGNORE INTO years(year) VALUES (?);", [(y,) for y in years])

    cur.execute("SELECT id, year FROM years;")
    year_map = {year: id_ for id_, year in cur.fetchall()}

    # Insert benefit categories
    categories = [
        "benefit payments",
        "expected subsidy receipts",
        "net benefit payments",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO benefit_categories(category) VALUES (?);",
        [(c,) for c in categories],
    )
    cur.execute("SELECT id, category FROM benefit_categories;")
    cat_map = {cat: id_ for id_, cat in cur.fetchall()}

    # Insert benefit_data rows
    benefit_rows_to_insert = []
    for yr, pay, subsidy, net in BENEFIT_PAYMENT_ROWS:
        year_id = year_map[yr]
        benefit_rows_to_insert.extend(
            [
                (year_id, cat_map["benefit payments"], pay),
                (year_id, cat_map["expected subsidy receipts"], subsidy),
                (year_id, cat_map["net benefit payments"], net),
            ]
        )

    cur.executemany(
        "INSERT OR REPLACE INTO benefit_data(year_id, category_id, amount) VALUES (?, ?, ?);",
        benefit_rows_to_insert,
    )

    # Insert distractor financial metrics
    distractor_rows = []
    for metric, values in DISTRACTOR_FIN_METRICS:
        if len(values) != len(years):
            raise ValueError("Length mismatch between years and distractor metric values")
        for yr, val in zip(years, values):
            distractor_rows.append((year_map[yr], metric, val))

    cur.executemany(
        "INSERT OR IGNORE INTO other_financials(year_id, metric, amount) VALUES (?, ?, ?);",
        distractor_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # keep idempotent – always build fresh

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic finance DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
