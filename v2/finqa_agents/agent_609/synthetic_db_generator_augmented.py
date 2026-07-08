import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator (v2)
-------------------------------------
This version adds a substantially richer schema so that:
  * The information required to solve the task is now split across
    multiple tables and joined by foreign-keys.
  * Dozens of *distractor* rows/metrics/bases are inserted so that an
    agent must identify the correct path rather than simply querying a
    single, obvious table.

Schema (v2)
===========
1. years
   • year INTEGER PRIMARY KEY
   • description TEXT

2. reporting_basis
   • basis_code TEXT PRIMARY KEY   (e.g. "GAAP", "AS_ADJ", "PRO_FORMA")
   • full_name  TEXT

3. metric_definitions
   • metric_id   INTEGER PRIMARY KEY AUTOINCREMENT
   • metric_name TEXT UNIQUE         (e.g. "Effective Tax Rate")

4. metric_values
   • year        INTEGER  REFERENCES years(year)
   • metric_id   INTEGER  REFERENCES metric_definitions(metric_id)
   • basis_code  TEXT     REFERENCES reporting_basis(basis_code)
   • value       REAL
   • PRIMARY KEY (year, metric_id, basis_code)

Only a *subset* of rows correspond to the real answer (Effective Tax Rate,
GAAP, 2015/2016).  Many other rows are randomly generated noise so that the
search space is far less trivial.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            year INTEGER PRIMARY KEY,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS reporting_basis (
            basis_code TEXT PRIMARY KEY,
            full_name  TEXT
        );

        CREATE TABLE IF NOT EXISTS metric_definitions (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS metric_values (
            year       INTEGER,
            metric_id  INTEGER,
            basis_code TEXT,
            value      REAL,
            PRIMARY KEY (year, metric_id, basis_code),
            FOREIGN KEY(year)       REFERENCES years(year),
            FOREIGN KEY(metric_id)  REFERENCES metric_definitions(metric_id),
            FOREIGN KEY(basis_code) REFERENCES reporting_basis(basis_code)
        );
        """
    )
    conn.commit()


def seed_reference_tables(conn: sqlite3.Connection):
    # Years 2014-2018 so the DB looks realistic
    years = [(y, f"Fiscal year {y}") for y in range(2014, 2019)]
    conn.executemany("INSERT OR IGNORE INTO years VALUES (?, ?);", years)

    # Reporting basis
    bases = [
        ("GAAP", "Generally Accepted Accounting Principles"),
        ("AS_ADJ", "As Adjusted (management)"),
        ("PRO_FORMA", "Pro-forma"),
    ]
    conn.executemany("INSERT OR IGNORE INTO reporting_basis VALUES (?, ?);", bases)

    # Metric definitions (with extra distractors)
    metrics = [
        "Effective Tax Rate",
        "Operating Income",
        "Revenue",
        "Net Income",
        "Total Assets",
        "Return on Equity",
        "Gross Margin",
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO metric_definitions (metric_name) VALUES (?);",
        [(m,) for m in metrics],
    )
    conn.commit()


def _get_metric_id(conn: sqlite3.Connection, metric_name: str) -> int:
    cur = conn.execute(
        "SELECT metric_id FROM metric_definitions WHERE metric_name = ?;", (metric_name,)
    )
    metric_id = cur.fetchone()[0]
    return metric_id


def seed_metric_values(conn: sqlite3.Connection):
    random.seed(42)
    # Insert *correct* rows first so we know they exist
    metric_id_tax = _get_metric_id(conn, "Effective Tax Rate")

    seed_rows = [
        (2016, metric_id_tax, "GAAP", 28.9),
        (2015, metric_id_tax, "GAAP", 27.2),
        # Also store As-Adjusted numbers to add confusion
        (2016, metric_id_tax, "AS_ADJ", 29.6),
        (2015, metric_id_tax, "AS_ADJ", 28.4),
    ]

    # Add noise: random values for many metrics / bases / years
    all_metric_ids = [
        _get_metric_id(conn, name)
        for (name,) in conn.execute("SELECT metric_name FROM metric_definitions;")
    ]
    years = [y for (y,) in conn.execute("SELECT year FROM years;")]
    bases = [b for (b,) in conn.execute("SELECT basis_code FROM reporting_basis;")]

    for y in years:
        for m_id in all_metric_ids:
            for b in bases:
                # Skip the rows we already inserted intentionally
                if (y, m_id, b) in {(r[0], r[1], r[2]) for r in seed_rows}:
                    continue
                # Generate plausible but irrelevant numbers
                val = round(random.uniform(5, 50), 1)
                seed_rows.append((y, m_id, b, val))

    conn.executemany(
        """
        INSERT OR REPLACE INTO metric_values (year, metric_id, basis_code, value)
        VALUES (?, ?, ?, ?);
        """,
        seed_rows,
    )
    conn.commit()


def generate_augmented_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        seed_reference_tables(conn)
        seed_metric_values(conn)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance SQLite database"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB that will be generated",
    )
    args = parser.parse_args()

    generate_augmented_db(Path(args.output))
