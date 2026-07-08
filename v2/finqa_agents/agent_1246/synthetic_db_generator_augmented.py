import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Synthetic Database Generator (Augmented Version)
================================================
This augmented generator purposefully produces a *busier* schema than the
minimal version so that an LLM agent must navigate additional tables and
irrelevant data on the way to the correct answer.

Schema Overview
---------------
1. companies
   - company_id  INTEGER PRIMARY KEY
   - name        TEXT UNIQUE

2. component_types
   - component_id INTEGER PRIMARY KEY
   - name         TEXT UNIQUE            -- e.g. "long_term_debt"

3. debt_components
   - id             INTEGER PRIMARY KEY AUTOINCREMENT
   - company_id     INTEGER  REFERENCES companies(company_id)
   - component_id   INTEGER  REFERENCES component_types(component_id)
   - fiscal_year    INTEGER
   - amount_mil     REAL                -- expressed in millions

4. instruments            (PURE NOISE for this particular task)
   - instrument_id INTEGER PRIMARY KEY
   - name          TEXT
   - coupon_pct    REAL
   - maturity_year INTEGER

5. instrument_amounts     (PURE NOISE)
   - id             INTEGER PRIMARY KEY AUTOINCREMENT
   - instrument_id  INTEGER  REFERENCES instruments(instrument_id)
   - company_id     INTEGER  REFERENCES companies(company_id)
   - fiscal_year    INTEGER
   - amount_mil     REAL

Key Design Choices
------------------
*  The *answer-relevant* information is stored only in `debt_components`.  The
   high-level figure “total debt” is intentionally *not* stored anywhere; it
   must be reconstructed by **summing** the short-term and long-term portions
   for the target company.
*  Additional tables (`instruments`, `instrument_amounts`) and extra rows for
   another company are added solely to increase the distraction factor.
"""

# ---------------------------------------------------------------------------
# Helper functions for schema & data creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id  INTEGER PRIMARY KEY,
            name        TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS component_types (
            component_id INTEGER PRIMARY KEY,
            name         TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_components (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            component_id  INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            amount_mil    REAL    NOT NULL,
            FOREIGN KEY (company_id)   REFERENCES companies(company_id),
            FOREIGN KEY (component_id) REFERENCES component_types(component_id)
        );
        """
    )

    # Noise tables — *not* needed for the solution but add realism/complexity
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS instruments (
            instrument_id INTEGER PRIMARY KEY,
            name          TEXT,
            coupon_pct    REAL,
            maturity_year INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS instrument_amounts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id  INTEGER NOT NULL,
            company_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            amount_mil     REAL    NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id),
            FOREIGN KEY (company_id)   REFERENCES companies(company_id)
        );
        """
    )

    conn.commit()


def insert_base_entities(conn: sqlite3.Connection) -> Tuple[int, int]:
    """Insert companies and component types. Return (aon_id, other_id)."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO companies (company_id, name) VALUES (?, ?);",
        [
            (1, "Aon plc"),
            (2, "Other Corp")
        ],
    )

    cur.executemany(
        "INSERT OR IGNORE INTO component_types (component_id, name) VALUES (?, ?);",
        [
            (1, "long_term_debt"),
            (2, "short_term_debt")
        ],
    )
    conn.commit()
    return 1, 2  # IDs are deterministic because we supplied them explicitly


def populate_debt_components(conn: sqlite3.Connection, aon_id: int, other_id: int):
    cur = conn.cursor()

    # Figures (in millions) drawn from the scenario description
    aon_rows: List[Tuple[int, int, int, float]] = [
        # (company_id, component_id, fiscal_year, amount_mil)
        (aon_id, 1, 2014, 4799.0),  # long-term debt 2014
        (aon_id, 2, 2014,  783.0),  # short-term portion 2014
        (aon_id, 1, 2015, 5175.0),  # long-term debt 2015
        (aon_id, 2, 2015,  562.0),  # short-term portion 2015
    ]

    # Insert some *irrelevant* rows for a second company + random years to add noise
    other_rows: List[Tuple[int, int, int, float]] = []
    for yr in range(2013, 2017):
        other_rows.append((other_id, 1, yr, random.uniform(1000, 8000)))
        other_rows.append((other_id, 2, yr, random.uniform(100, 1000)))

    cur.executemany(
        """
        INSERT INTO debt_components
            (company_id, component_id, fiscal_year, amount_mil)
        VALUES (?,?,?,?);
        """,
        aon_rows + other_rows,
    )
    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection):
    """Fill the irrelevant `instruments` / `instrument_amounts` tables with data."""
    cur = conn.cursor()
    instruments = [
        (1, "5.00% Senior Notes 2020", 5.00, 2020),
        (2, "4.75% Senior Notes 2045", 4.75, 2045),
        (3, "Mystery Bond", 7.25, 2030),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO instruments (instrument_id, name, coupon_pct, maturity_year) VALUES (?,?,?,?);",
        instruments,
    )

    # Attach arbitrary amounts for multiple companies / years (pure noise)
    noise_rows: List[Tuple[int, int, int, float]] = []
    for instr_id in [1, 2, 3]:
        for company_id in [1, 2]:
            for yr in [2013, 2014, 2015, 2016]:
                noise_rows.append((instr_id, company_id, yr, random.uniform(10, 900)))

    cur.executemany(
        """
        INSERT INTO instrument_amounts (instrument_id, company_id, fiscal_year, amount_mil)
        VALUES (?,?,?,?);
        """,
        noise_rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved (will be overwritten).",
    )
    args = parser.parse_args()

    # Ensure we start from a clean slate
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        aon_id, other_id = insert_base_entities(conn)
        populate_debt_components(conn, aon_id, other_id)
        populate_noise_tables(conn)  # additional complexity
    finally:
        conn.close()


if __name__ == "__main__":
    main()