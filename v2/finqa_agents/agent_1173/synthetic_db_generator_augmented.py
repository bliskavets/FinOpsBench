import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
------------------------------------
Creates an augmented, significantly more complex SQLite database that still
encodes the information necessary to answer the question:

    "In 2003 what was the ratio of the investor services to treasury services revenues?"

Compared with the minimal database, the augmented version:
1. Splits revenue into quarterly facts (four-way hop to obtain annual totals).
2. Stores business units in a separate dimension table and links using foreign
   keys (requiring a join).
3. Adds a number of extra business units, additional years and irrelevant rows
   to increase surface area and possible distractors.

Schema
------
BusinessUnit(
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT UNIQUE NOT NULL,
    parent_id     INTEGER,              -- optional hierarchical grouping
    FOREIGN KEY(parent_id) REFERENCES BusinessUnit(id)
)

RevenueFact(
    business_unit_id   INTEGER NOT NULL,
    fiscal_year        INTEGER NOT NULL,
    fiscal_quarter     INTEGER NOT NULL,  -- 1..4
    revenue_millions   REAL    NOT NULL,
    PRIMARY KEY (business_unit_id, fiscal_year, fiscal_quarter),
    FOREIGN KEY(business_unit_id) REFERENCES BusinessUnit(id)
)

Only the RevenueFact rows for (Treasury Services, 2003) and (Investor Services,
2003) are required for the task, but many more rows are inserted to mislead a
naïve agent.
"""

###############################################################################
# Helper functions
###############################################################################

def _ensure_dir(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)


def _exec_script(conn: sqlite3.Connection, script: str):
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()

###############################################################################
# Main generator
###############################################################################

def generate_database(db_path: str = "synthetic_finance.db") -> None:
    """Create the augmented synthetic finance database at *db_path*."""
    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)

    # ---------------------------------------------------------------------
    # Create / reset schema
    # ---------------------------------------------------------------------
    schema_sql = """
    PRAGMA foreign_keys = ON;

    DROP TABLE IF EXISTS RevenueFact;
    DROP TABLE IF EXISTS BusinessUnit;

    CREATE TABLE BusinessUnit (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL,
        parent_id   INTEGER,
        FOREIGN KEY(parent_id) REFERENCES BusinessUnit(id)
    );

    CREATE TABLE RevenueFact (
        business_unit_id   INTEGER NOT NULL,
        fiscal_year        INTEGER NOT NULL,
        fiscal_quarter     INTEGER NOT NULL,
        revenue_millions   REAL    NOT NULL,
        PRIMARY KEY (business_unit_id, fiscal_year, fiscal_quarter),
        FOREIGN KEY(business_unit_id) REFERENCES BusinessUnit(id)
    );
    """
    _exec_script(conn, schema_sql)

    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Populate dimension table BusinessUnit
    # ------------------------------------------------------------------
    business_units: List[str] = [
        "Treasury Services",
        "Investor Services",
        "Institutional Trust Services",
        "Corporate Lending",
        "Wealth Management",
        "Retail Banking",
        "Asset Management",
        "Treasury Services – Cash Management",   # distractor sub-unit
        "Investor Services – Custody"
    ]

    cur.executemany(
        "INSERT INTO BusinessUnit(name) VALUES (?);",
        [(name,) for name in business_units]
    )

    # Helper mapping name -> id
    cur.execute("SELECT id, name FROM BusinessUnit;")
    id_map: Dict[str, int] = {name: bid for bid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate RevenueFact — QUARTERLY
    # ------------------------------------------------------------------

    def quarterly_split(total: float) -> List[float]:
        """Return a deterministic list of 4 quarterly values that sum to *total*."""
        # Use an arbitrary but deterministic weight vector
        weights = [0.25, 0.24, 0.26, 0.25]
        quarters = [round(total * w, 2) for w in weights]
        # Adjust last quarter to fix any rounding drift
        quarters[-1] = round(total - sum(quarters[:-1]), 2)
        return quarters

    rows: List[Tuple[int, int, int, float]] = []

    # 1. Required business units for the question — use exact totals from the
    #    original table (all values in millions USD)
    required_totals = {
        "Treasury Services": 1927.0,
        "Investor Services": 1449.0,
    }
    for bu_name, total in required_totals.items():
        for q, value in enumerate(quarterly_split(total), start=1):
            rows.append((id_map[bu_name], 2003, q, value))

    # 2. Add distractor data: other business units, extra years, etc.
    import random
    random.seed(42)

    for bu_name in business_units:
        for year in [2001, 2002, 2004, 2005]:
            # Skip adding rows we have just inserted for 2003 / required units to
            # avoid duplicates.
            base = random.uniform(500, 3000)
            for q, value in enumerate(quarterly_split(base), start=1):
                rows.append((id_map[bu_name], year, q, value))

    # Also fill other business units for 2003 with random numbers
    for bu_name in business_units:
        if bu_name in required_totals:
            continue
        base = random.uniform(500, 3000)
        for q, value in enumerate(quarterly_split(base), start=1):
            rows.append((id_map[bu_name], 2003, q, value))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO RevenueFact(business_unit_id, fiscal_year, fiscal_quarter, revenue_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite file to create / overwrite.",
    )
    args = parser.parse_args()
    generate_database(args.output)


if __name__ == "__main__":
    main()
