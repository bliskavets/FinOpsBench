import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""Synthetic DB Generator (Augmented)
-------------------------------------
This generator builds a richer SQLite schema than the minimal version.  
The goal is to make the path to the relevant data (operating-lease rental
expense and capital-lease gross cost) less direct so that an agent must
reason over several tables or use multiple tools.

Schema overview
===============
1. lease_types
   • lease_type_id INTEGER   PRIMARY KEY
   • name          TEXT      ('operating', 'capital', etc.)

2. lease_expenses           -- annual expense figures by lease type
   • expense_id     INTEGER PRIMARY KEY
   • lease_type_id  INTEGER  FK → lease_types
   • fiscal_year    INTEGER
   • amount         REAL     -- USD in millions

3. facilities                -- each leased facility
   • facility_id    INTEGER PRIMARY KEY
   • name           TEXT
   • lease_type_id  INTEGER  FK → lease_types

4. facility_valuations       -- year-specific valuation / gross cost
   • facility_id    INTEGER  FK → facilities
   • fiscal_year    INTEGER
   • gross_cost     REAL     -- USD in millions
   • PRIMARY KEY (facility_id, fiscal_year)

5. (Decoy) department_expenses   -- completely irrelevant to the task
   • dept_id        INTEGER
   • fiscal_year    INTEGER
   • overhead       REAL
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_parent_dir(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    cur.executemany(stmt, rows)


def generate_augmented_finance_db(db_path: str = "synthetic_finance.db"):
    _ensure_parent_dir(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. lease_types
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_types (
            lease_type_id INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );
        """
    )

    _exec_many(
        cur,
        "INSERT OR IGNORE INTO lease_types (lease_type_id, name) VALUES (?, ?);",
        [
            (1, "operating"),
            (2, "capital"),
            (3, "finance")  # decoy type
        ],
    )

    # ------------------------------------------------------------------
    # 2. lease_expenses
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_expenses (
            expense_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_type_id INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(lease_type_id)
        );
        """
    )

    # Populate: operating lease expenses 2013-2017
    operating_expenses = [
        (1, 2013, 23.0),
        (1, 2014, 22.0),
        (1, 2015, 21.0),  # key figure
        (1, 2016, 20.0),
        (1, 2017, 19.0),
    ]
    # Add some capital lease expenses as distractors
    capital_expenses = [
        (2, 2015, 5.0),
        (2, 2016, 5.1),
    ]

    _exec_many(
        cur,
        "INSERT INTO lease_expenses (lease_type_id, fiscal_year, amount) VALUES (?, ?, ?);",
        operating_expenses + capital_expenses,
    )

    # ------------------------------------------------------------------
    # 3. facilities
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facilities (
            facility_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            lease_type_id INTEGER NOT NULL,
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(lease_type_id)
        );
        """
    )

    facilities_data = [
        ("Utility plant JV facilities", 2),  # capital lease asset of interest
        ("Corporate HQ offices", 1),          # operating lease facility (decoy)
        ("Regional data center", 2),         # another capital lease asset (decoy)
    ]

    _exec_many(
        cur,
        "INSERT INTO facilities (name, lease_type_id) VALUES (?, ?);",
        facilities_data,
    )

    # Map facility names to generated IDs to insert valuations
    cur.execute("SELECT facility_id, name FROM facilities;")
    id_map = {name: fid for fid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 4. facility_valuations
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_valuations (
            facility_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            gross_cost   REAL    NOT NULL,
            PRIMARY KEY (facility_id, fiscal_year),
            FOREIGN KEY (facility_id) REFERENCES facilities(facility_id)
        );
        """
    )

    valuations = [
        # Our target capital asset
        (id_map["Utility plant JV facilities"], 2014, 157.0),
        (id_map["Utility plant JV facilities"], 2015, 156.0),  # key figure
        (id_map["Utility plant JV facilities"], 2016, 155.0),

        # Valuations for other facilities (decoys)
        (id_map["Corporate HQ offices"], 2015, 90.0),
        (id_map["Regional data center"], 2015, 45.0),
    ]

    _exec_many(
        cur,
        "INSERT OR REPLACE INTO facility_valuations (facility_id, fiscal_year, gross_cost) VALUES (?, ?, ?);",
        valuations,
    )

    # ------------------------------------------------------------------
    # 5. department_expenses (pure noise)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS department_expenses (
            dept_id      INTEGER,
            fiscal_year  INTEGER,
            overhead     REAL,
            PRIMARY KEY (dept_id, fiscal_year)
        );
        """
    )

    overhead_rows = [
        (10, 2015, 12.5),
        (20, 2015, 8.3),
        (10, 2016, 13.0),
    ]
    _exec_many(
        cur,
        "INSERT OR REPLACE INTO department_expenses (dept_id, fiscal_year, overhead) VALUES (?, ?, ?);",
        overhead_rows,
    )

    # Finalize
    conn.commit()
    conn.close()

    print(f"Augmented synthetic finance DB created at: {db_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for harder agentic reasoning tasks."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database." 
    )
    args = parser.parse_args()

    generate_augmented_finance_db(args.output)
