import argparse
import sqlite3
import random
from pathlib import Path

"""
Synthetic DB (augmented version)
--------------------------------
This version makes the schema richer and noisier compared to the minimal
one used in the previous step.  The goal is to create extra hops and
potential distractions for an agent while *still* keeping the true path
available.

Schema (SQLite)
===============
1. companies
   - id            INTEGER PRIMARY KEY
   - company_name  TEXT NOT NULL UNIQUE
   - sector        TEXT

2. benchmarks
   - id            INTEGER PRIMARY KEY
   - benchmark_name TEXT NOT NULL UNIQUE
   - category       TEXT                -- e.g. "broad_index", "industry_index"

3. cumulative_returns
   - entity_type   TEXT CHECK(entity_type IN ('company','benchmark'))
   - entity_id     INTEGER             -- FK to companies.id or benchmarks.id
   - year          INTEGER
   - cumulative_value REAL             -- assumes $100 invested at t0

   PRIMARY KEY (entity_type, entity_id, year)


Data rules
==========
• The *only* rows required to answer the task are:
    JPMorgan Chase cumulative values for 2013-2018.
• We add a bunch of irrelevant rows (other companies, other benchmarks,
  extra years) so that naïve agents have a harder time.

The synthetic generator is deterministic (seed fixed) so tests are
reproducible.
"""

# ---------------------------------------------------------------------------
# True data necessary for the answer
# ---------------------------------------------------------------------------
JPM_VALUES = [
    (2013, 100.00),
    (2014, 109.88),
    (2015, 119.07),
    (2016, 160.23),
    (2017, 203.07),
    (2018, 189.57),
]

BENCHMARK_DATA = {
    "kbw bank index": [
        (2013, 100.00), (2014, 109.36), (2015, 109.90),
        (2016, 141.23), (2017, 167.49), (2018, 137.82),
    ],
    "s&p financial index": [
        (2013, 100.00), (2014, 115.18), (2015, 113.38),
        (2016, 139.17), (2017, 169.98), (2018, 147.82),
    ],
    "s&p 500 index": [
        (2013, 100.00), (2014, 113.68), (2015, 115.24),
        (2016, 129.02), (2017, 157.17), (2018, 150.27),
    ],
}

# ---------------------------------------------------------------------------
# Irrelevant / distracting synthetic information
# ---------------------------------------------------------------------------
OTHER_COMPANIES = {
    "acme corp": "industrial",
    "globex": "technology",
    "initech": "information services",
    "hooli": "technology",
}

OTHER_BENCHMARKS = {
    "dow jones industrial average": "broad_index",
    "nasdaq composite": "broad_index",
}

# Seed so we get deterministic pseudo-random numbers
RANDOM_SEED = 42
random.seed(RANDOM_SEED)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS cumulative_returns;
        DROP TABLE IF EXISTS benchmarks;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL UNIQUE,
            sector TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE benchmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            benchmark_name TEXT NOT NULL UNIQUE,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            entity_type TEXT CHECK(entity_type IN ('company','benchmark')) NOT NULL,
            entity_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            PRIMARY KEY (entity_type, entity_id, year)
        );
        """
    )

    conn.commit()


def _insert_companies(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Primary target company first
    cur.execute(
        "INSERT INTO companies (company_name, sector) VALUES (?, ?)",
        ("jpmorgan chase", "financial"),
    )

    # Other companies (distractors)
    for name, sector in OTHER_COMPANIES.items():
        cur.execute(
            "INSERT INTO companies (company_name, sector) VALUES (?, ?)",
            (name, sector),
        )

    conn.commit()


def _insert_benchmarks(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Real benchmarks from scenario
    for bench_name in BENCHMARK_DATA.keys():
        cur.execute(
            "INSERT INTO benchmarks (benchmark_name, category) VALUES (?, ?)",
            (bench_name, "industry_index"),
        )

    # Extraneous benchmarks
    for bench_name, cat in OTHER_BENCHMARKS.items():
        cur.execute(
            "INSERT INTO benchmarks (benchmark_name, category) VALUES (?, ?)",
            (bench_name, cat),
        )

    conn.commit()


def _get_company_id(conn: sqlite3.Connection, company_name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE company_name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Company '{company_name}' not found")
    return row[0]


def _get_benchmark_id(conn: sqlite3.Connection, benchmark_name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM benchmarks WHERE benchmark_name = ?", (benchmark_name,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"Benchmark '{benchmark_name}' not found")
    return row[0]


def _insert_returns_for_company(conn: sqlite3.Connection, company_name: str, data):
    """data is list of (year, cumulative_value)"""
    cur = conn.cursor()
    comp_id = _get_company_id(conn, company_name)
    cur.executemany(
        "INSERT INTO cumulative_returns (entity_type, entity_id, year, cumulative_value) VALUES ('company', ?, ?, ?)",
        [(comp_id, year, value) for year, value in data],
    )
    conn.commit()


def _insert_returns_for_benchmark(conn: sqlite3.Connection, bench_name: str, data):
    cur = conn.cursor()
    bench_id = _get_benchmark_id(conn, bench_name)
    cur.executemany(
        "INSERT INTO cumulative_returns (entity_type, entity_id, year, cumulative_value) VALUES ('benchmark', ?, ?, ?)",
        [(bench_id, year, value) for year, value in data],
    )
    conn.commit()


def _generate_irrelevant_returns(start_year=2007, end_year=2022):
    """Synthetic random walk around $100 for fillers"""
    values = {}
    for year in range(start_year, end_year + 1):
        # Drift around 100 with noise
        if year == start_year:
            prev = 100.0
        else:
            prev = values[year - 1]
        # Random annual change between -20 and +30
        change_pct = random.uniform(-0.20, 0.30)
        values[year] = round(prev * (1 + change_pct), 2)
    return [(y, v) for y, v in values.items()]


def populate_data(conn: sqlite3.Connection):
    # Insert companies / benchmarks metadata
    _insert_companies(conn)
    _insert_benchmarks(conn)

    # True series for JPMorgan
    _insert_returns_for_company(conn, "jpmorgan chase", JPM_VALUES)

    # True series for scenario benchmarks
    for b_name, data in BENCHMARK_DATA.items():
        _insert_returns_for_benchmark(conn, b_name, data)

    # Add irrelevant returns for other companies (2007-2022)
    for other_company in OTHER_COMPANIES.keys():
        irr_data = _generate_irrelevant_returns()
        _insert_returns_for_company(conn, other_company, irr_data)

    # Add irrelevant returns for extra benchmarks
    for other_bench in OTHER_BENCHMARKS.keys():
        irr_data = _generate_irrelevant_returns()
        _insert_returns_for_benchmark(conn, other_bench, irr_data)

    # Also insert *additional* years for JPMorgan to distract (2007-2012)
    early_years_data = _generate_irrelevant_returns(2007, 2012)
    _insert_returns_for_company(conn, "jpmorgan chase", early_years_data)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with noise & richer schema")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to store the SQLite database")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
