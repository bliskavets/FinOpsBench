import argparse
import sqlite3
import os
import random
from typing import List, Tuple

# ---------------------------------------------------------------------------
# This script is an *augmented* version of the simple generator that was built
# in step-2.  We now create a small relational schema that more closely
# resembles how a real-world market-data warehouse might look.  The goal is to
# introduce additional indirection (foreign keys, alias tables, noisy data,
# etc.) so that the agent has to take multiple reasoning hops when navigating
# the exposed tool APIs.
# ---------------------------------------------------------------------------

DB_NAME = "synthetic_finance.db"

# -------------------------  Data used for the ground-truth answer  ---------
# We reuse the same figures that appeared in the annual report so that the
# official answer (0.985) stays invariant.  *Do not* change these numbers or
# the downstream tests will break.
CORE_YEARLY_DATA = {
    "kbw_bank_index": {
        2012: 100.00,
        2013: 137.76,
        2014: 150.66,
        2015: 151.39,
        2016: 194.55,
        2017: 230.72,
    },
    "sp_financial_index": {
        2012: 100.00,
        2013: 135.59,
        2014: 156.17,
        2015: 153.72,
        2016: 188.69,
        2017: 230.47,
    },
    # Noise indices (values are totally artificial)
    "sp_500_index": {
        2012: 100.00,
        2013: 132.37,
        2014: 150.48,
        2015: 152.55,
        2016: 170.78,
        2017: 208.05,
    },
    "dow_jones_index": {
        2012: 100.00,
        2013: 129.12,
        2014: 146.77,
        2015: 148.21,
        2016: 165.09,
        2017: 198.23,
    },
}

# List of (alias, canonical_name) pairs.  The alias table is *key* for the
# multi-hop solution path: the agent first has to map the free-text names that
# appear in the question (“KBW Bank Index”, “S&P Financial Index”) back to the
# canonical identifiers stored in the DB.
ALIASES: List[Tuple[str, str]] = [
    ("KBW Bank Index", "kbw_bank_index"),
    ("KBW", "kbw_bank_index"),
    ("S&P Financial Index", "sp_financial_index"),
    ("S&P Financial", "sp_financial_index"),
    ("S&P 500 Index", "sp_500_index"),
    ("DJI", "dow_jones_index"),
]

# For extra distraction we create synthetic *quarterly* figures that are not
# required for the official answer.  We simply jitter the yearly figure within
# ±5 %.

def generate_quarterly_values(year_value: float) -> Tuple[float, float, float, float]:
    q_values = []
    base = year_value / 4.0
    for _ in range(4):
        jitter = random.uniform(-0.05, 0.05)  # ±5 %
        q_values.append(round(base * (1 + jitter), 4))
    return tuple(q_values)


# ------------------------------  Schema  -----------------------------------
SCHEMA_SQL = [
    "DROP TABLE IF EXISTS quarterly_performance;",
    "DROP TABLE IF EXISTS yearly_performance;",
    "DROP TABLE IF EXISTS index_alias;",
    "DROP TABLE IF EXISTS indices;",
    # `indices` – master table
    """
    CREATE TABLE indices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        category TEXT,
        inception_year INTEGER
    );
    """,
    # `index_alias` – maps multiple aliases to the same canonical index
    """
    CREATE TABLE index_alias(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alias TEXT NOT NULL UNIQUE,
        index_id INTEGER NOT NULL,
        FOREIGN KEY(index_id) REFERENCES indices(id)
    );
    """,
    # `yearly_performance` – yearly cumulative total return data
    """
    CREATE TABLE yearly_performance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        index_id INTEGER NOT NULL,
        year INTEGER NOT NULL,
        value REAL NOT NULL,
        FOREIGN KEY(index_id) REFERENCES indices(id)
    );
    """,
    # `quarterly_performance` – *noise* table not needed for the answer
    """
    CREATE TABLE quarterly_performance(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        index_id INTEGER NOT NULL,
        year INTEGER NOT NULL,
        quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
        value REAL NOT NULL,
        FOREIGN KEY(index_id) REFERENCES indices(id)
    );
    """,
]


# ---------------------------  Population logic  ----------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    for statement in SCHEMA_SQL:
        cur.execute(statement)
    conn.commit()


def populate_indices(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = []
    for name in CORE_YEARLY_DATA.keys():
        # Extremely rough category assignment just for flavour
        cat = "financial" if "financial" in name else "broad_market"
        rows.append((name, cat, 1990))
    cur.executemany(
        "INSERT INTO indices(name, category, inception_year) VALUES(?,?,?)", rows
    )
    conn.commit()


def populate_aliases(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Fetch mapping from canonical name → id so we can resolve foreign keys
    cur.execute("SELECT id, name FROM indices")
    id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    rows = [(alias, id_by_name[canonical]) for alias, canonical in ALIASES]
    cur.executemany(
        "INSERT INTO index_alias(alias, index_id) VALUES(?,?)", rows
    )
    conn.commit()


def populate_yearly(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM indices")
    id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    rows = []
    for name, yearly_dict in CORE_YEARLY_DATA.items():
        idx = id_by_name[name]
        for yr, val in yearly_dict.items():
            rows.append((idx, yr, val))
    cur.executemany(
        "INSERT INTO yearly_performance(index_id, year, value) VALUES(?,?,?)", rows
    )
    conn.commit()


def populate_quarterly(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM indices")
    id_by_name = {row[1]: row[0] for row in cur.fetchall()}

    rows = []
    for name, yearly_dict in CORE_YEARLY_DATA.items():
        idx = id_by_name[name]
        for yr, year_val in yearly_dict.items():
            q1, q2, q3, q4 = generate_quarterly_values(year_val)
            rows.extend(
                [
                    (idx, yr, 1, q1),
                    (idx, yr, 2, q2),
                    (idx, yr, 3, q3),
                    (idx, yr, 4, q4),
                ]
            )
    cur.executemany(
        """
        INSERT INTO quarterly_performance(index_id, year, quarter, value)
        VALUES(?,?,?,?)
        """,
        rows,
    )
    conn.commit()


# ------------------------------  Entrypoint  -------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_NAME,
        help="Path where the SQLite database should be stored",
    )
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_indices(conn)
        populate_aliases(conn)
        populate_yearly(conn)
        populate_quarterly(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()