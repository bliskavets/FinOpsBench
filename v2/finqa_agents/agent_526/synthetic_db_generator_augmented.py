import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a more elaborate SQLite database than the minimal one used in the
non-augmented environment.  The data model is still centred around *financial
metrics per company per fiscal year*, but we normalise the schema into
multiple tables and sprinkle in additional (irrelevant) companies, metrics and
years so that answering the question requires multiple, well-chosen hops.

Schema
======
companies
    id      INTEGER PRIMARY KEY AUTOINCREMENT
    name    TEXT    UNIQUE NOT NULL

metrics
    id      INTEGER PRIMARY KEY AUTOINCREMENT
    name    TEXT    UNIQUE NOT NULL

financials
    company_id  INTEGER  NOT NULL  REFERENCES companies(id)
    metric_id   INTEGER  NOT NULL  REFERENCES metrics(id)
    year        INTEGER  NOT NULL
    amount_mn   INTEGER  NOT NULL            -- amounts are in *millions*
    PRIMARY KEY (company_id, metric_id, year)

Only the two rows for *Marathon Oil • Asset retirement obligations • 2007/2008*
are needed to compute the target answer (1 134 + 965 = 2 099).  Everything else
is filler designed to mislead overly-greedy agents.
"""

COMPANIES = [
    "Marathon Oil",
    "ExxonMobil",
    "Chevron",
]

METRICS = [
    "asset retirement obligations",
    "capital expenditure",
    "revenue",
]

YEARS = list(range(2005, 2011))  # 2005 … 2010 inclusive

# Authoritative figures (question-critical rows)
MARATHON_OIL_ARO = {
    2007: 1_134,
    2008:   965,
}


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            company_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount_mn  INTEGER NOT NULL,
            PRIMARY KEY (company_id, metric_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        )
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert deterministic yet *mostly* irrelevant data."""

    random.seed(42)  # reproducibility
    cur = conn.cursor()

    # Insert companies & metrics – capture generated IDs
    cur.executemany("INSERT OR IGNORE INTO companies (name) VALUES (?)", [(c,) for c in COMPANIES])
    cur.executemany("INSERT OR IGNORE INTO metrics (name) VALUES (?)", [(m,) for m in METRICS])

    # Helper maps for FK look-ups
    cur.execute("SELECT id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM metrics")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    rows = []
    for comp in COMPANIES:
        for met in METRICS:
            for yr in YEARS:
                # Ground-truth rows for our target → insert *exact* values
                if comp == "Marathon Oil" and met == "asset retirement obligations" and yr in MARATHON_OIL_ARO:
                    amt = MARATHON_OIL_ARO[yr]
                else:
                    # Generate distractor numbers: 500–3 000 (millions)
                    amt = random.randint(500, 3000)
                rows.append(
                    (
                        company_id_map[comp],
                        metric_id_map[met],
                        yr,
                        amt,
                    )
                )

    cur.executemany(
        """
        INSERT OR REPLACE INTO financials
            (company_id, metric_id, year, amount_mn)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    # Ensure parent folder exists (helps under some execution harnesses)
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
