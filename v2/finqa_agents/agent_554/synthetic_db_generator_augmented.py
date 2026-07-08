import argparse
import sqlite3
from typing import List, Tuple

"""
This *augmented* database generator makes the schema considerably richer than
in the minimal version so that answering the very same question (outstanding
shares implicit in Humana’s dividend declared on 2018-11-02) requires a
multi-hop path across several tables.  A few decoy rows and entities are also
sprinkled in to increase search space.

Schema ---------------------------------------------------------------
1. Companies
   id INTEGER  PK
   name TEXT   UNIQUE NOT NULL
   ticker TEXT UNIQUE NOT NULL

2. Events – generic corporate events
   id INTEGER  PK
   company_id INTEGER  FK→Companies(id)
   event_type TEXT     (e.g. "DIVIDEND_DECLARATION", "EARNINGS_RELEASE")
   event_date TEXT ISO YYYY-MM-DD

3. DividendAmounts – monetary figures attached to a dividend event
   event_id INTEGER  FK→Events(id)
   component_type TEXT  ("PER_SHARE", "TOTAL")
   amount REAL          (numeric figure)
   unit TEXT            ("USD", "USD_THOUSANDS", "USD_MILLIONS")
   PRIMARY KEY (event_id, component_type)

Only the PER_SHARE & TOTAL rows for Humana on 2018-11-02 are ultimately needed
for the final answer, yet we seed many unrelated rows to mislead naïve agents.
"""

###############################################################################
# Helpers
###############################################################################

COMPANIES: List[Tuple[str, str]] = [
    ("Humana", "HUM"),
    ("Acme Corp", "ACM"),
    ("Globex Inc", "GLX"),
]

# Dividend declarations of interest + noise
DIVIDEND_EVENTS: List[Tuple[str, str]] = [
    ("Humana", "2016-11-02"),
    ("Humana", "2017-11-03"),
    ("Humana", "2018-11-02"),  # <- target row
    ("Acme Corp", "2018-11-02"),
    ("Globex Inc", "2019-02-15"),
]

# Monetary components for each event (component_type, amount, unit)
# For noise events we pick random-ish numbers; for the target event we use the
# real 0.50 USD per-share and 68 USD-millions total.
DIVIDEND_COMPONENTS = {
    ("Humana", "2016-11-02"): [
        ("PER_SHARE", 0.29, "USD"),
        ("TOTAL", 40, "USD_MILLIONS"),
    ],
    ("Humana", "2017-11-03"): [
        ("PER_SHARE", 0.40, "USD"),
        ("TOTAL", 58, "USD_MILLIONS"),
    ],
    ("Humana", "2018-11-02"): [
        ("PER_SHARE", 0.50, "USD"),
        ("TOTAL", 68, "USD_MILLIONS"),
    ],
    ("Acme Corp", "2018-11-02"): [
        ("PER_SHARE", 1.10, "USD"),
        ("TOTAL", 12, "USD_MILLIONS"),
    ],
    ("Globex Inc", "2019-02-15"): [
        ("PER_SHARE", 0.15, "USD"),
        ("TOTAL", 3, "USD_MILLIONS"),
    ],
}

###############################################################################
# DB build routines
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            ticker TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS Events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            event_date TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES Companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS DividendAmounts (
            event_id INTEGER NOT NULL,
            component_type TEXT NOT NULL,   -- PER_SHARE or TOTAL
            amount REAL NOT NULL,
            unit TEXT NOT NULL,             -- currency / scale indicator
            PRIMARY KEY (event_id, component_type),
            FOREIGN KEY (event_id) REFERENCES Events(id)
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert companies and keep ID mapping
    company_id_map = {}
    for name, ticker in COMPANIES:
        cur.execute(
            "INSERT INTO Companies (name, ticker) VALUES (?, ?);",
            (name, ticker),
        )
        company_id_map[name] = cur.lastrowid

    # Insert events
    event_id_map = {}
    for company_name, date in DIVIDEND_EVENTS:
        company_id = company_id_map[company_name]
        cur.execute(
            """
            INSERT INTO Events (company_id, event_type, event_date)
            VALUES (?, 'DIVIDEND_DECLARATION', ?);
            """,
            (company_id, date),
        )
        event_id_map[(company_name, date)] = cur.lastrowid

    # Insert dividend monetary components
    for key, components in DIVIDEND_COMPONENTS.items():
        event_id = event_id_map[key]
        for comp_type, amount, unit in components:
            cur.execute(
                """
                INSERT INTO DividendAmounts (event_id, component_type, amount, unit)
                VALUES (?, ?, ?, ?);
                """,
                (event_id, comp_type, amount, unit),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="The SQLite DB file to create.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()