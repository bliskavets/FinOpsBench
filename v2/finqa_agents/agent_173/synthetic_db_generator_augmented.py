import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This augmented generator builds on the simple database created in the
base version but introduces a richer relational schema and a larger
amount of *distractor* data so that an agent must navigate a more
complex environment to obtain the numbers that matter.

Schema (Augmented)
==================
companies
    company_id   INTEGER PRIMARY KEY AUTOINCREMENT
    ticker       TEXT     UNIQUE NOT NULL
    name         TEXT

metrics
    metric_id    INTEGER PRIMARY KEY AUTOINCREMENT
    metric_code  TEXT     UNIQUE NOT NULL   -- e.g. 'basic_shares'
    description  TEXT

yearly_share_values
    company_id   INTEGER   NOT NULL  REFERENCES companies(company_id)
    metric_id    INTEGER   NOT NULL  REFERENCES metrics(metric_id)
    year         INTEGER   NOT NULL
    value        REAL      NOT NULL

    PRIMARY KEY (company_id, metric_id, year)

We deliberately add extra companies (noise) and extra metrics (noise)
to mislead a naïve strategy.  However, the correct answer is still
obtainable by selecting the `basic_shares` metric for the company with
ticker "LMCO".
"""

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker     TEXT UNIQUE NOT NULL,
            name       TEXT
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_code  TEXT UNIQUE NOT NULL,
            description  TEXT
        );

        CREATE TABLE IF NOT EXISTS yearly_share_values (
            company_id INTEGER NOT NULL REFERENCES companies(company_id),
            metric_id  INTEGER NOT NULL REFERENCES metrics(metric_id),
            year       INTEGER NOT NULL,
            value      REAL    NOT NULL,
            PRIMARY KEY (company_id, metric_id, year)
        );
        """
    )
    con.commit()


def populate_reference_data(con: sqlite3.Connection):
    """Insert reference lists of companies and metrics."""
    cur = con.cursor()

    # Companies – include both the target company and distractors.
    companies = [
        ("LMCO", "Lockheed Martin Corporation"),  # target
        ("NOC", "Northrop Grumman Corporation"),
        ("BA", "The Boeing Company"),
        ("GD", "General Dynamics Corporation"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO companies (ticker, name) VALUES (?, ?);",
        companies,
    )

    # Metrics – real plus distractors.
    metrics = [
        ("basic_shares", "Weighted-average common shares outstanding – basic EPS computations (millions)"),
        ("diluted_shares", "Weighted-average common shares outstanding – diluted EPS computations (millions)"),
        ("dilutive_awards", "Dilutive effect of equity awards (millions)"),
        ("treasury_shares", "Treasury shares held (millions)"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics (metric_code, description) VALUES (?, ?);",
        metrics,
    )
    con.commit()


def _get_id(cur: sqlite3.Cursor, table: str, pk_col: str, value_col: str, value):
    cur.execute(f"SELECT {pk_col} FROM {table} WHERE {value_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{table}.{value_col} '{value}' not found")
    return row[0]


def populate_yearly_data(con: sqlite3.Connection):
    """Populate the yearly_share_values table with data for multiple companies."""
    cur = con.cursor()

    # Helper to fetch ids
    lmco_id = _get_id(cur, "companies", "company_id", "ticker", "LMCO")
    noc_id = _get_id(cur, "companies", "company_id", "ticker", "NOC")
    ba_id = _get_id(cur, "companies", "company_id", "ticker", "BA")

    basic_id = _get_id(cur, "metrics", "metric_id", "metric_code", "basic_shares")
    diluted_id = _get_id(cur, "metrics", "metric_id", "metric_code", "diluted_shares")
    dilutive_id = _get_id(cur, "metrics", "metric_id", "metric_code", "dilutive_awards")
    treasury_id = _get_id(cur, "metrics", "metric_id", "metric_code", "treasury_shares")

    # Data rows: (company_id, metric_id, year, value)
    rows = []

    # --- Target company LMCO ---
    rows.extend(
        [
            # Basic
            (lmco_id, basic_id, 2016, 299.3),
            (lmco_id, basic_id, 2015, 310.3),
            (lmco_id, basic_id, 2014, 316.8),
            # Diluted
            (lmco_id, diluted_id, 2016, 303.1),
            (lmco_id, diluted_id, 2015, 314.7),
            (lmco_id, diluted_id, 2014, 322.4),
            # Dilutive awards
            (lmco_id, dilutive_id, 2016, 3.8),
            (lmco_id, dilutive_id, 2015, 4.4),
            (lmco_id, dilutive_id, 2014, 5.6),
            # Treasury shares (random numbers)
            (lmco_id, treasury_id, 2016, 20.0),
            (lmco_id, treasury_id, 2015, 18.5),
            (lmco_id, treasury_id, 2014, 17.0),
        ]
    )

    # --- Add distractor companies ---
    for cid, company in [(noc_id, "NOC"), (ba_id, "BA")]:
        # Random-ish values so that simple heuristics don’t work.
        for yr, basic, diluted, awards in [
            (2016, 350.1, 360.4, 6.2),
            (2015, 349.2, 358.7, 6.0),
            (2014, 348.0, 357.3, 5.8),
        ]:
            rows.append((cid, basic_id, yr, basic))
            rows.append((cid, diluted_id, yr, diluted))
            rows.append((cid, dilutive_id, yr, awards))
            rows.append((cid, treasury_id, yr, 10.0 + (yr - 2014) * 1.1))

    cur.executemany(
        "INSERT OR REPLACE INTO yearly_share_values (company_id, metric_id, year, value) VALUES (?, ?, ?, ?);",
        rows,
    )
    con.commit()


def main(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        populate_reference_data(con)
        populate_yearly_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated.",
    )
    args = parser.parse_args()

    main(args.output)
