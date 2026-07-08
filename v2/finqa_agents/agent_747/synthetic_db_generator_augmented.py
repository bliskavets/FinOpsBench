import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* synthetic finance database than the minimal version.  The
schema is purposely normalised and contains plenty of distractor data so that
an agent has to navigate multiple tables (and ignore irrelevant ones) to
retrieve the two numbers necessary for answering the LKQ-Corporation question.

Schema overview
===============
companies(
    id          INTEGER PRIMARY KEY,
    name        TEXT UNIQUE NOT NULL,
    sector      TEXT
)

return_series(
    company_id  INTEGER NOT NULL REFERENCES companies(id),
    date        TEXT NOT NULL,              -- ISO-8601 YYYY-MM-DD
    index_value REAL NOT NULL,
    PRIMARY KEY (company_id, date)
)

index_metadata(
    company_id  INTEGER NOT NULL REFERENCES companies(id) PRIMARY KEY,
    base_date   TEXT NOT NULL               -- e.g. "2007-12-31"
)

# Extra, purely distractor tables
prices_daily(
    company_id  INTEGER,
    date        TEXT,
    close_price REAL
)
"""

# ----------------------------------------------------------------------------
# Constants & seed data
# ----------------------------------------------------------------------------
LKQ_SERIES = [
    ("2007-12-31", 100),
    ("2008-12-31", 55),
    ("2009-12-31", 93),
    ("2010-12-31", 108),
    ("2011-12-31", 143),
    ("2012-12-31", 201),
]

OTHER_COMPANIES = [
    ("Acme Holdings", "Industrials"),
    ("Globex Corp", "Technology"),
    ("Soylent Inc", "Consumer Staples"),
    ("Initech", "Technology"),
    ("Umbrella Corp", "Healthcare"),
    ("Stark Industries", "Industrials"),
    ("Wayne Enterprises", "Financials"),
    ("Oceanic Airlines", "Industrials"),
    ("Wonka Industries", "Consumer Discretionary"),
]

# Deterministic randomness
random.seed(42)


def generate_random_return_series(base_value: float = 100.0):
    """Create a 6-year end-of-year index series with random walk."""
    series = []
    current = base_value
    for year in range(2007, 2013):  # inclusive 2012
        date = f"{year}-12-31"
        if year > 2007:
            delta = random.uniform(-0.4, 0.7)  # −40 % to +70 %
            current = max(1.0, current * (1 + delta))
        series.append((date, round(current, 2)))
    return series


def build_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            sector  TEXT
        );

        CREATE TABLE return_series (
            company_id  INTEGER NOT NULL,
            date        TEXT NOT NULL,
            index_value REAL NOT NULL,
            PRIMARY KEY (company_id, date),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE index_metadata (
            company_id INTEGER PRIMARY KEY,
            base_date  TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        /* Distractor table: raw closing prices for random days */
        CREATE TABLE prices_daily (
            company_id  INTEGER,
            date        TEXT,
            close_price REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert companies
    # ------------------------------------------------------------------
    # First the target company (LKQ)
    companies_data = [("LKQ Corporation", "Consumer Discretionary")] + OTHER_COMPANIES
    cur.executemany("INSERT INTO companies(name, sector) VALUES (?, ?);", companies_data)

    # Fetch generated IDs
    cur.execute("SELECT id, name FROM companies;")
    id_lookup = {name.lower(): cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert return series and metadata
    # ------------------------------------------------------------------
    # LKQ
    lkq_cid = id_lookup["lkq corporation"]
    cur.executemany(
        "INSERT INTO return_series(company_id, date, index_value) VALUES (?, ?, ?);",
        [(lkq_cid, d, v) for d, v in LKQ_SERIES],
    )
    cur.execute(
        "INSERT INTO index_metadata(company_id, base_date) VALUES (?, ?);",
        (lkq_cid, "2007-12-31"),
    )

    # Other companies (random synthetic data)
    for name, _sector in OTHER_COMPANIES:
        cid = id_lookup[name.lower()]
        series = generate_random_return_series()
        cur.executemany(
            "INSERT INTO return_series(company_id, date, index_value) VALUES (?, ?, ?);",
            [(cid, d, v) for d, v in series],
        )
        cur.execute(
            "INSERT INTO index_metadata(company_id, base_date) VALUES (?, ?);",
            (cid, "2007-12-31"),
        )

    # ------------------------------------------------------------------
    # Populate prices_daily with random noise (distractor)
    # ------------------------------------------------------------------
    def random_dates(start: datetime, days: int, step: int = 30):
        current = start
        for _ in range(days):
            yield current.strftime("%Y-%m-%d")
            current += timedelta(days=step)

    for cid in id_lookup.values():
        for date_str in random_dates(datetime(2012, 1, 1), 12):  # monthly for 1 year
            price = random.uniform(5.0, 150.0)
            cur.execute(
                "INSERT INTO prices_daily(company_id, date, close_price) VALUES (?, ?, ?);",
                (cid, date_str, round(price, 2)),
            )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
