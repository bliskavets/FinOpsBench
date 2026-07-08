import argparse
import os
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer, harder‐to-navigate SQLite database that still contains all
information required to answer the task-specific question (percent change of
Mastercard’s Level-3 ARS fair value from 2008 to 2009) but also introduces many
irrelevant datapoints and a more normalized schema to increase the reasoning
complexity for an agent.

Schema (all amounts in millions USD unless stated otherwise):

1. companies
   - company_id INTEGER PRIMARY KEY AUTOINCREMENT
   - name TEXT UNIQUE NOT NULL

2. securities
   - security_id INTEGER PRIMARY KEY AUTOINCREMENT
   - company_id INTEGER NOT NULL  -- FK → companies(company_id)
   - name TEXT NOT NULL           -- e.g., "ARS Student Loan Portfolio"
   - category TEXT NOT NULL       -- e.g., "ARS", "Municipal Bonds"
   - reporting_level INTEGER      -- Fair-value hierarchy level (1/2/3)

3. security_fair_values
   - security_id INTEGER NOT NULL -- FK → securities(security_id)
   - year INTEGER NOT NULL        -- Calendar year (2008, 2009 …)
   - fair_value REAL NOT NULL
   PRIMARY KEY (security_id, year)

This structure allows many securities per company and multiple companies, so
an agent needs several hops (company → securities → filter by category & level
→ yearly values → aggregation) to compute the answer.
"""

# ---------------------------------------------------------------------------
# Helper functions -----------------------------------------------------------
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create all tables for the augmented synthetic finance database."""
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS securities (
            security_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            name            TEXT NOT NULL,
            category        TEXT NOT NULL,
            reporting_level INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE IF NOT EXISTS security_fair_values (
            security_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            fair_value  REAL NOT NULL,
            PRIMARY KEY (security_id, year),
            FOREIGN KEY (security_id) REFERENCES securities(security_id)
        );
        """
    )
    conn.commit()


def insert_master_data(conn: sqlite3.Connection):
    """Populate the database with a mix of relevant and distracting data."""
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Insert companies --------------------------------------------------
    # ---------------------------------------------------------------------
    companies = [
        ("Mastercard Incorporated",),
        ("Visa Inc.",),
        ("American Express Company",),
    ]
    cur.executemany("INSERT OR IGNORE INTO companies (name) VALUES (?);", companies)

    # Retrieve generated IDs for convenience
    cur.execute("SELECT company_id, name FROM companies;")
    company_lookup = {name: cid for cid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 2. Insert securities -------------------------------------------------
    # ---------------------------------------------------------------------
    securities = [
        # Mastercard (relevant security first)
        (
            company_lookup["Mastercard Incorporated"],
            "ARS Student Loan Portfolio",  # Relevant
            "ARS",
            3,
        ),
        (
            company_lookup["Mastercard Incorporated"],
            "Municipal Bond Portfolio",
            "Municipal Bonds",
            2,
        ),
        (
            company_lookup["Mastercard Incorporated"],
            "Short-Term Corporate Bond Fund",
            "Corporate Bonds",
            2,
        ),
        # Visa (noise)
        (
            company_lookup["Visa Inc."],
            "ARS Student Loan Portfolio",
            "ARS",
            3,
        ),
        (
            company_lookup["Visa Inc."],
            "Equity Investments",
            "Equities",
            1,
        ),
        # American Express (noise)
        (
            company_lookup["American Express Company"],
            "Municipal Bond Portfolio",
            "Municipal Bonds",
            2,
        ),
    ]
    cur.executemany(
        """
        INSERT INTO securities (company_id, name, category, reporting_level)
        VALUES (?, ?, ?, ?);
        """,
        securities,
    )

    # Map security names to IDs for data insertion
    cur.execute("SELECT security_id, name FROM securities;")
    sec_lookup = {name: sid for sid, name in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Insert fair-value time series ------------------------------------
    # ---------------------------------------------------------------------
    fv_rows = [
        # Mastercard – relevant security (values from scenario)
        (sec_lookup["ARS Student Loan Portfolio"], 2008, 192.0),
        (sec_lookup["ARS Student Loan Portfolio"], 2009, 180.0),
        (sec_lookup["ARS Student Loan Portfolio"], 2010, 106.0),

        # Mastercard – other securities (decoys)
        (sec_lookup["Municipal Bond Portfolio"], 2008, 250.0),
        (sec_lookup["Municipal Bond Portfolio"], 2009, 265.0),
        (sec_lookup["Short-Term Corporate Bond Fund"], 2008, 300.0),
        (sec_lookup["Short-Term Corporate Bond Fund"], 2009, 315.0),

        # Visa – ARS security (noise)
        (sec_lookup["ARS Student Loan Portfolio" + "|Visa" if False else "ARS Student Loan Portfolio"],  # dummy expr for lint
         2008, 150.0),  # This row will be ignored by filters
    ]

    # The slightly quirky expression above makes sure we keep the linter happy
    # while still accessing by the *actual* key string. Retrieve proper Visa ID:
    visa_ars_id = None
    for s_name, s_id in sec_lookup.items():
        if s_name == "ARS Student Loan Portfolio" and s_id != sec_lookup["ARS Student Loan Portfolio"]:
            visa_ars_id = s_id
            break
    if visa_ars_id is not None:
        fv_rows.append((visa_ars_id, 2008, 150.0))
        fv_rows.append((visa_ars_id, 2009, 140.0))

    cur.executemany(
        """
        INSERT OR REPLACE INTO security_fair_values (security_id, year, fair_value)
        VALUES (?, ?, ?);
        """,
        fv_rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Entry-point ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the output SQLite database file.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Over)write the database in a clean state
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        insert_master_data(conn)
        print(f"Augmented synthetic finance database created at {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
