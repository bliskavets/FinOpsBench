import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the minimal version used in the
earlier steps.  The goal is to introduce additional entities, relationships
and rows so that an agent must traverse a multi-hop reasoning path while still
keeping the ground-truth data intact.

Schema (star-schema-like)
-------------------------
companies
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL

years
    id          INTEGER PRIMARY KEY
    calendar    INTEGER UNIQUE NOT NULL   -- e.g. 2013

metrics
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL      -- e.g. "Total Operating Revenues"

financials
    company_id  INTEGER NOT NULL          REFERENCES companies(id)
    year_id     INTEGER NOT NULL          REFERENCES years(id)
    metric_id   INTEGER NOT NULL          REFERENCES metrics(id)
    value_mil   INTEGER NOT NULL          -- amount in millions of USD
    PRIMARY KEY (company_id, year_id, metric_id)

The *financials* fact table therefore requires three joins to resolve a human
query expressed via natural names (company, metric, calendar year).

Additional decoy data is inserted so that the database contains multiple
companies, multiple metrics and multiple years.  Only a single row, however,
(UPC, 2012, Total Operating Revenues) and (UPC, 2013, Total Operating
Revenues) are crucial for deriving the correct answer.
"""

# ---------------------------------------------------------------------------
# Helpers for reproducible random data (for decoy rows only)
# ---------------------------------------------------------------------------
RND = random.Random(42)

def random_amount(low: int = 15000, high: int = 26000) -> int:
    """Return a semi-plausible random revenue figure in millions."""
    return RND.randint(low, high)

# ---------------------------------------------------------------------------
# Core generation logic
# ---------------------------------------------------------------------------
COMPANIES: List[str] = [
    "Union Pacific Corporation",  # our ground-truth company (UPC)
    "BNSF Railway Company",       # decoy 1
    "CSX Transportation",        # decoy 2
]

YEARS: List[int] = list(range(2010, 2016))  # 2010-2015 inclusive

METRICS: List[str] = [
    "Total Operating Revenues",      # metric required for the task
    "Total Freight Revenues",        # decoy metric 1
    "Other Revenues",                # decoy metric 2
    "Operating Income",              # decoy metric 3
]

# Ground-truth values for UPC total operating revenue
UPC_REVENUE_GROUND_TRUTH: List[Tuple[int, int]] = [
    (2012, 20926),
    (2013, 21963),
]

# Optional extra realistic value for 2014 so that ratios cannot be computed by
# mistake if the agent chooses the wrong denominator.
UPC_REVENUE_EXTRA: List[Tuple[int, int]] = [
    (2014, 23988),
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS years (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financials (
            company_id INTEGER NOT NULL REFERENCES companies(id),
            year_id    INTEGER NOT NULL REFERENCES years(id),
            metric_id  INTEGER NOT NULL REFERENCES metrics(id),
            value_mil  INTEGER NOT NULL,
            PRIMARY KEY (company_id, year_id, metric_id)
        );
        """
    )
    conn.commit()


def populate_dimension_table(conn: sqlite3.Connection, table: str, values: List[str | int]) -> None:
    cur = conn.cursor()
    cur.executemany(
        f"INSERT OR IGNORE INTO {table} (name) VALUES (?)" if table != "years" else
        "INSERT OR IGNORE INTO years (calendar) VALUES (?)",
        [(v,) for v in values],
    )
    conn.commit()


def get_lookup_dict(conn: sqlite3.Connection, table: str, column: str = "name") -> dict[str | int, int]:
    """Return a mapping from value -> id for the specified dimension table."""
    cur = conn.cursor()
    cur.execute(f"SELECT id, {column} FROM {table};")
    rows = cur.fetchall()
    return {row[1]: row[0] for row in rows}


def populate_financials(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Build lookup dictionaries ------------------------------------------------
    comp_lookup = get_lookup_dict(conn, "companies")
    year_lookup = get_lookup_dict(conn, "years", column="calendar")
    metric_lookup = get_lookup_dict(conn, "metrics")

    # 1) Insert ground-truth rows for UPC total operating revenues --------------
    upc_id = comp_lookup["Union Pacific Corporation"]
    metric_id = metric_lookup["Total Operating Revenues"]

    data: List[Tuple[int, int, int, int]] = []  # (company_id, year_id, metric_id, value_mil)

    for year, value in UPC_REVENUE_GROUND_TRUTH + UPC_REVENUE_EXTRA:
        data.append((upc_id, year_lookup[year], metric_id, value))

    # 2) Create decoy data for other companies / metrics / years ---------------
    for comp_name in COMPANIES:
        comp_id = comp_lookup[comp_name]
        for year in YEARS:
            y_id = year_lookup[year]
            for metric_name in METRICS:
                m_id = metric_lookup[metric_name]

                # Skip already inserted ground-truth rows (avoid unique PK violation)
                if (
                    comp_name == "Union Pacific Corporation" and
                    metric_name == "Total Operating Revenues" and
                    year in {yr for yr, _ in UPC_REVENUE_GROUND_TRUTH + UPC_REVENUE_EXTRA}
                ):
                    continue

                # Generate plausible but *random* value
                value = random_amount()
                data.append((comp_id, y_id, m_id, value))

    # Bulk insert ----------------------------------------------------------------
    cur.executemany(
        """
        INSERT OR REPLACE INTO financials (company_id, year_id, metric_id, value_mil)
        VALUES (?, ?, ?, ?)
        """,
        data,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database (SQLite).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists ---------------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # (Re)create the DB ---------------------------------------------------------
    if os.path.exists(args.output):
        os.remove(args.output)  # start fresh so schema matches exactly

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_dimension_table(conn, "companies", COMPANIES)
        populate_dimension_table(conn, "years", YEARS)  # special: uses calendar column
        populate_dimension_table(conn, "metrics", METRICS)
        populate_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
