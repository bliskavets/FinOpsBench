import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite schema than the minimal version shipped in
`synthetic_db_generator.py`.  The goal is to introduce additional tables and
records so that answering the same "expected-volatility" question now requires
more hops and the agent must ignore plenty of distracting information.

Schema (high-level)
===================
companies
    id INTEGER  PRIMARY KEY
    name TEXT   UNIQUE

assumption_types
    id INTEGER  PRIMARY KEY
    description TEXT  UNIQUE   -- e.g. "expected volatility"

assumption_values
    id INTEGER  PRIMARY KEY
    company_id INTEGER  REFERENCES companies(id)
    assumption_type_id INTEGER  REFERENCES assumption_types(id)
    fiscal_year INTEGER
    value REAL

Only the *intersection* (Republic Services Inc. × expected volatility × years
2008-2010) is critical for the benchmark.  Everything else is noise that makes
exploration harder.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

RANDOM_SEED = 42  # deterministic so the generator is repeatable
random.seed(RANDOM_SEED)


def _insert_many(cur, sql, rows):
    """Convenience wrapper around executemany with commit."""
    cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Data builders
# ---------------------------------------------------------------------------

def build_companies(cur):
    companies = [
        (1, "Republic Services Inc."),
        (2, "Waste Management, Inc."),
        (3, "Allied Waste Industries, Inc."),
        (4, "Acme Recycling Corp."),
    ]
    _insert_many(cur, "INSERT INTO companies (id, name) VALUES (?, ?)", companies)


def build_assumption_types(cur):
    types = [
        (1, "expected volatility"),
        (2, "risk-free interest rate"),
        (3, "dividend yield"),
        (4, "expected life (years)"),
        (5, "contractual life (years)"),
        (6, "expected forfeiture rate"),
    ]
    _insert_many(cur, "INSERT INTO assumption_types (id, description) VALUES (?, ?)", types)


def _random_value(base, spread=5):
    """Return a base ± random percentage spread."""
    return round(base + random.uniform(-spread, spread), 2)


def build_assumption_values(cur):
    # Critical rows for the task (company 1, assumption 1)
    critical_rows = [
        # id will auto-increment
        (1, 1, 1, 2008, 27.3),
        (2, 1, 1, 2009, 28.7),
        (3, 1, 1, 2010, 28.6),
    ]

    cur.executemany(
        "INSERT INTO assumption_values (company_id, assumption_type_id, fiscal_year, value) "
        "VALUES (?, ?, ?, ?)",
        [(r[1], r[2], r[3], r[4]) for r in critical_rows],
    )

    # Generate LOTS of noisy rows for other companies / assumptions / years
    other_company_ids = [2, 3, 4]
    assumption_type_ids = [1, 2, 3, 4, 5, 6]
    years = list(range(2006, 2013))

    rows = []
    for c in other_company_ids:
        for a in assumption_type_ids:
            for y in years:
                # Skip if we would overwrite the critical rows
                if c == 1 and a == 1 and y in {2008, 2009, 2010}:
                    continue
                base = 25.0 if a == 1 else 3.0  # arbitrary base values
                rows.append((c, a, y, _random_value(base)))

    # Also add *other* assumptions for the target company so the agent must
    # filter by assumption_type
    for a in [2, 3, 4, 5, 6]:
        for y in years:
            base = 2.0
            rows.append((1, a, y, _random_value(base, spread=1)))

    cur.executemany(
        "INSERT INTO assumption_values (company_id, assumption_type_id, fiscal_year, value) "
        "VALUES (?, ?, ?, ?)",
        rows,
    )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        cur = conn.cursor()

        # Schema definitions
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                id   INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS assumption_types (
                id   INTEGER PRIMARY KEY,
                description TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS assumption_values (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                assumption_type_id INTEGER NOT NULL,
                fiscal_year INTEGER NOT NULL,
                value REAL NOT NULL,
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(assumption_type_id) REFERENCES assumption_types(id)
            );
            """
        )

        # Populate
        build_companies(cur)
        build_assumption_types(cur)
        build_assumption_values(cur)

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
