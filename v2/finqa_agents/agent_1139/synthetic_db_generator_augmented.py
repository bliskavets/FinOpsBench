import argparse
import sqlite3
from datetime import date, timedelta
import random

"""synthetic_db_generator_augmented.py
Creates a *richer* SQLite database than the minimal version.  The schema is
split into several normalized tables so that an agent must perform joins
(abstracted away by higher–level tools) to reach the needed data.

Schema
------
1. fiscal_year
   id           INTEGER  PK
   year         INTEGER  e.g. 2018
   start_date   TEXT     ISO date string
   end_date     TEXT     ISO date string

2. instrument_type
   id           INTEGER  PK
   name         TEXT     e.g. "interest rate instruments"
   asset_class  TEXT     generic class such as "rate", "fx", etc.

3. var_measure
   id               INTEGER  PK
   instrument_id    INTEGER  FK -> instrument_type(id)
   fiscal_year_id   INTEGER  FK -> fiscal_year(id)
   metric           TEXT     description (always "one-day VaR" in this dataset)
   fair_value_mv    REAL     fair-value impact (in millions)

4. commentary  (pure distraction – never used by the tools)
   id           INTEGER  PK
   instrument_id INTEGER FK
   note         TEXT

Only two specific rows are essential to answer the target question:
    – interest-rate instruments for FY 2018 (33.2)
    – interest-rate instruments for FY 2017 (25.1)
But many more rows are added for realism and to increase search noise.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

CREATE_FISCAL_YEAR = """
CREATE TABLE IF NOT EXISTS fiscal_year (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER UNIQUE NOT NULL,
    start_date TEXT NOT NULL,
    end_date   TEXT NOT NULL
);
"""

CREATE_INSTRUMENT_TYPE = """
CREATE TABLE IF NOT EXISTS instrument_type (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    asset_class TEXT NOT NULL
);
"""

CREATE_VAR_MEASURE = """
CREATE TABLE IF NOT EXISTS var_measure (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    instrument_id INTEGER NOT NULL,
    fiscal_year_id INTEGER NOT NULL,
    metric TEXT NOT NULL,
    fair_value_mv REAL NOT NULL,
    FOREIGN KEY (instrument_id) REFERENCES instrument_type(id),
    FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id)
);
"""

CREATE_COMMENTARY = """
CREATE TABLE IF NOT EXISTS commentary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    instrument_id INTEGER NOT NULL,
    note TEXT NOT NULL,
    FOREIGN KEY (instrument_id) REFERENCES instrument_type(id)
);
"""

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def _daterange(year: int):
    """Return (start_date, end_date) tuple for a fictitious fiscal year."""
    # Assume fiscal year ends last Sunday of May for consistency with sample
    # For simplicity we'll take May 27 for 2018, May 28 for 2017, etc.
    end_dates = {
        2016: date(2016, 5, 29),
        2017: date(2017, 5, 28),
        2018: date(2018, 5, 27),
        2019: date(2019, 5, 26),
    }
    end_date = end_dates.get(year, date(year, 5, 31))
    start_date = end_date - timedelta(days=364)
    return start_date.isoformat(), end_date.isoformat()


def insert_fiscal_years(conn: sqlite3.Connection, years):
    fy_map = {}
    for y in years:
        start, end = _daterange(y)
        cur = conn.execute(
            "INSERT INTO fiscal_year (year, start_date, end_date) VALUES (?, ?, ?)"
            " ON CONFLICT(year) DO NOTHING;",
            (y, start, end),
        )
        if cur.lastrowid is None:
            # record already exists (because of ON CONFLICT) – retrieve id
            id_ = conn.execute("SELECT id FROM fiscal_year WHERE year = ?", (y,)).fetchone()[0]
        else:
            id_ = cur.lastrowid
        fy_map[y] = id_
    return fy_map


def insert_instrument_types(conn: sqlite3.Connection, instrument_rows):
    """instrument_rows: list of (name, asset_class)"""
    inst_map = {}
    for name, asset in instrument_rows:
        cur = conn.execute(
            "INSERT INTO instrument_type (name, asset_class) VALUES (?, ?)"
            " ON CONFLICT(name) DO NOTHING;",
            (name, asset),
        )
        if cur.lastrowid is None:
            id_ = conn.execute("SELECT id FROM instrument_type WHERE name = ?", (name,)).fetchone()[0]
        else:
            id_ = cur.lastrowid
        inst_map[name] = id_
    return inst_map


def insert_var_data(conn: sqlite3.Connection, inst_map, fy_map, data_rows):
    """data_rows: (instrument_name, year, fair_value_mv)"""
    for inst_name, yr, fv in data_rows:
        conn.execute(
            """
            INSERT INTO var_measure (instrument_id, fiscal_year_id, metric, fair_value_mv)
            VALUES (?, ?, 'one-day VaR', ?);
            """,
            (inst_map[inst_name], fy_map[yr], fv),
        )
    conn.commit()


def insert_commentary(conn: sqlite3.Connection, inst_map):
    notes = [
        "Portfolio moderately sensitive to short-end curve moves.",
        "Hedging program offsets most of the exposure.",
        "Limited liquidity observed during holiday periods.",
    ]
    for inst_id in inst_map.values():
        for _ in range(random.randint(1, 3)):
            conn.execute(
                "INSERT INTO commentary (instrument_id, note) VALUES (?, ?);",
                (inst_id, random.choice(notes)),
            )
    conn.commit()

# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_database(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    # 1. create schema
    conn.executescript(
        CREATE_FISCAL_YEAR + CREATE_INSTRUMENT_TYPE + CREATE_VAR_MEASURE + CREATE_COMMENTARY
    )

    # 2. dimension tables
    years = [2016, 2017, 2018, 2019]
    fy_map = insert_fiscal_years(conn, years)

    instruments = [
        ("interest rate instruments", "rate"),
        ("foreign currency instruments", "fx"),
        ("commodity instruments", "commodity"),
        ("equity instruments", "equity"),
        ("credit default swaps", "credit"),  # distraction
        ("inflation swaps", "rate"),           # distraction
    ]
    inst_map = insert_instrument_types(conn, instruments)

    # 3. fact table – core values and random noise
    core_data = [
        ("interest rate instruments", 2018, 33.2),
        ("interest rate instruments", 2017, 25.1),
    ]

    # Add plausible but irrelevant rows
    random.seed(42)
    noise_data = []
    for inst_name, _ in instruments:
        for yr in years:
            # avoid duplicating the core rows
            if (inst_name, yr) in [(r[0], r[1]) for r in core_data]:
                continue
            # generate a random fair-value number between 0.5 and 50.0
            val = round(random.uniform(0.5, 50.0), 1)
            noise_data.append((inst_name, yr, val))

    insert_var_data(conn, inst_map, fy_map, core_data + noise_data)

    # 4. commentary (pure distraction)
    insert_commentary(conn, inst_map)

    conn.close()

# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB to create",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
