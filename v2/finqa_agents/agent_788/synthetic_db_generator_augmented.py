import argparse
import os
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates an *augmented* SQLite database that is intentionally more
complex than the minimal DB produced in step-2.  It introduces extra tables,
additional companies, superfluous statement types, and revenue-change
components so that the reasoning path to the final answer becomes longer and
potentially confusing for an unwary agent.

Schema (augmented)
==================
1. companies
   ├── company_id INTEGER PRIMARY KEY
   └── name       TEXT UNIQUE NOT NULL

2. statement_types
   ├── type_id INTEGER PRIMARY KEY
   └── name    TEXT UNIQUE NOT NULL     -- e.g. "net_revenue", "gross_profit"

3. financials   (aggregated figures – one row per company/year/type)
   ├── company_id INTEGER  REFERENCES companies(company_id)
   ├── year       INTEGER  NOT NULL
   ├── type_id    INTEGER  REFERENCES statement_types(type_id)
   └── amount     REAL     NOT NULL     -- stored in *millions* USD
   PRIMARY KEY(company_id, year, type_id)

4. revenue_change_components  (granular "+/-" building blocks)
   ├── company_id INTEGER  REFERENCES companies(company_id)
   ├── base_year  INTEGER  NOT NULL     -- year against which variance applied
   ├── target_year INTEGER NOT NULL     -- year that variance leads to
   ├── component  TEXT     NOT NULL     -- human description
   └── amount     REAL     NOT NULL     -- +/- in millions
   PRIMARY KEY(company_id, base_year, target_year, component)

Only a subset of these data are required to answer the question **“What is the
net change in net revenue during 2008?”**  Nevertheless, we also inject a
number of irrelevant rows (extra companies, years, statement types, random
numbers) to add noise.
"""

###########################################################################
# Helper functions
###########################################################################

def rnd(mag=2000):
    """Return a random float centred on 0 with magnitude ~mag (for distractors)."""
    return round(random.uniform(-mag, mag), 1)

###########################################################################
# Data-population routines
###########################################################################

def populate_core_data(cur):
    """Insert the *essential* rows required for solving the target task."""
    # ------------------------------------------------------------------
    # 1) Companies
    # ------------------------------------------------------------------
    cur.execute("INSERT INTO companies (name) VALUES (?);", ("Entergy Louisiana LLC",))
    entergy_id = cur.lastrowid

    # Extra company – distraction
    cur.execute("INSERT INTO companies (name) VALUES (?);", ("Gulf South Power Co.",))
    gulf_id = cur.lastrowid

    # ------------------------------------------------------------------
    # 2) Statement types
    # ------------------------------------------------------------------
    statement_types = [
        "net_revenue",
        "gross_revenue",
        "operating_income",
        "ebitda",
    ]
    for st in statement_types:
        cur.execute("INSERT INTO statement_types (name) VALUES (?);", (st,))
    # Look-up helper (name → id)
    cur.execute("SELECT type_id, name FROM statement_types;")
    type_map = {name: tid for tid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3) Aggregated financials – include *both* relevant and irrelevant rows
    # ------------------------------------------------------------------
    financial_rows = [
        # Essential rows for the **answer**
        (entergy_id, 2007, type_map["net_revenue"], 991.1),
        (entergy_id, 2008, type_map["net_revenue"], 959.2),

        # A slew of irrelevancies
        (entergy_id, 2006, type_map["net_revenue"], 985.0),
        (entergy_id, 2009, type_map["net_revenue"], 972.3),
        (entergy_id, 2008, type_map["gross_revenue"], 3742.8),
        (gulf_id,    2007, type_map["net_revenue"], rnd()),
        (gulf_id,    2008, type_map["net_revenue"], rnd()),
        (gulf_id,    2008, type_map["ebitda"],       rnd()),
    ]
    cur.executemany(
        """
        INSERT INTO financials (company_id, year, type_id, amount)
        VALUES (?, ?, ?, ?);
        """,
        financial_rows,
    )

    # ------------------------------------------------------------------
    # 4) Revenue-change components (variance analysis)
    #    These values *sum* to the 2008 vs 2007 delta (-31.9)
    # ------------------------------------------------------------------
    component_rows = [
        # company_id, base_year, target_year, component, amount (millions)
        (entergy_id, 2007, 2008, "Retail electric price variance",   -17.1),
        (entergy_id, 2007, 2008, "Purchased power capacity variance", -12.0),
        (entergy_id, 2007, 2008, "Net wholesale revenue variance",    -7.4),
        (entergy_id, 2007, 2008, "Other",                              4.6),

        # Noisy rows – unrelated variances
        (entergy_id, 2006, 2007, "Hurricane Rita impact",            rnd(100)),
        (gulf_id,    2007, 2008, "Transmission adjustment",          rnd(50)),
    ]
    cur.executemany(
        """
        INSERT INTO revenue_change_components
              (company_id, base_year, target_year, component, amount)
        VALUES (?, ?, ?, ?, ?);
        """,
        component_rows,
    )


def populate_distractor_data(cur, num_years=5):
    """Fill the DB with extra random data to increase search space."""
    # Create additional fake companies
    fake_companies = [f"Fictitious Energy #{i}" for i in range(1, 6)]
    for name in fake_companies:
        cur.execute("INSERT INTO companies (name) VALUES (?);", (name,))
    cur.execute("SELECT company_id FROM companies WHERE name LIKE 'Fictitious%';")
    fake_ids = [row[0] for row in cur.fetchall()]

    # Obtain existing statement types
    cur.execute("SELECT type_id FROM statement_types;")
    type_ids = [row[0] for row in cur.fetchall()]

    # Randomly populate financials & components for noise
    for cid in fake_ids:
        for year in range(2005, 2005 + num_years):
            for tid in type_ids:
                cur.execute(
                    "INSERT INTO financials (company_id, year, type_id, amount) VALUES (?, ?, ?, ?);",
                    (cid, year, tid, rnd()),
                )
            # Random variance components (do not necessarily add up)
            for _ in range(3):
                cur.execute(
                    """
                    INSERT INTO revenue_change_components
                          (company_id, base_year, target_year, component, amount)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (
                        cid,
                        year - 1,
                        year,
                        f"Random component {_}",
                        rnd(50),
                    ),
                )

###########################################################################
# Main entry-point
###########################################################################

def create_database(db_path: str):
    """Create and fully populate the augmented SQLite database."""
    os.makedirs(Path(db_path).resolve().parent, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-keys enforcement
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS statement_types (
            type_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financials (
            company_id INTEGER NOT NULL REFERENCES companies(company_id),
            year       INTEGER NOT NULL,
            type_id    INTEGER NOT NULL REFERENCES statement_types(type_id),
            amount     REAL    NOT NULL,
            PRIMARY KEY (company_id, year, type_id)
        );

        CREATE TABLE IF NOT EXISTS revenue_change_components (
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            base_year   INTEGER NOT NULL,
            target_year INTEGER NOT NULL,
            component   TEXT NOT NULL,
            amount      REAL NOT NULL,
            PRIMARY KEY (company_id, base_year, target_year, component)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate with data
    # ------------------------------------------------------------------
    populate_core_data(cur)
    populate_distractor_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
