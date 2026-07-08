import argparse
import os
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
===================================
This *augmented* version of the synthetic-database generator introduces a
richer schema that purposely spreads the information relevant to the task
(the total company head-count per year) across multiple tables so that an
agent has to perform at least one additional hop (aggregation) to recover it.

Schema (augmented)
------------------
1. departments
       dept_id      INTEGER  PRIMARY KEY
       name         TEXT     UNIQUE       -- e.g. "Technology"
       is_active    INTEGER  DEFAULT 1    -- 1 == still exists, 0 == closed

2. dept_employee_counts
       rec_id       INTEGER  PRIMARY KEY
       dept_id      INTEGER              -- FK → departments.dept_id
       year         INTEGER
       headcount    INTEGER              -- #employees assigned to the dept

The *dept_employee_counts* table contains one row per department per year.  In
order to know the total number of employees in a given fiscal year, the agent
must SUM the head-counts for **all** departments that existed during that
period.

To make the environment noisier, we:
* Add two extra departments ("Marketing" and "Legal") that are **inactive**
  starting 2001, acting as distractors.
* Insert data for an additional year (1998) which is not needed for the
  question but may serve as a potential detour.

Nevertheless, when the agent aggregates the 1999 and 2000 figures across all
active departments for those years, the totals exactly equal the values in the
original scenario (17 213 for 1999 and 17 604 for 2000).
"""

# ---------------------------------------------------------------------------
# Constants –– deterministic synthetic data (hard-coded for clarity)
# ---------------------------------------------------------------------------

DEPARTMENTS: List[Tuple[int, str, int]] = [
    # dept_id, name, is_active
    (1, "Global Services", 1),
    (2, "Investment Servicing", 1),
    (3, "Technology", 1),
    (4, "Human Resources", 1),
    (5, "Finance", 1),
    # Distractor departments
    (6, "Marketing", 0),
    (7, "Legal", 0),
]

# year → {dept_id: headcount}
DEPT_COUNTS = {
    1998: {
        1: 6800,
        2: 4300,
        3: 3800,
        4: 390,
        5: 300,
        6: 200,
        7: 150,
    },
    1999: {
        1: 7000,
        2: 5000,
        3: 4000,
        4: 500,
        5: 713,
        6: 0,    # marketing dept formed later
        7: 0,
    },
    2000: {
        1: 7200,
        2: 5100,
        3: 4100,
        4: 504,
        5: 700,
        6: 0,
        7: 0,
    },
    2001: {
        1: 8200,
        2: 5800,
        3: 4600,
        4: 553,
        5: 600,
        6: 0,  # department closed
        7: 0,
    },
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _remove_if_exists(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE departments (
            dept_id   INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL,
            is_active INTEGER DEFAULT 1
        );

        CREATE TABLE dept_employee_counts (
            rec_id   INTEGER PRIMARY KEY,
            dept_id  INTEGER NOT NULL,
            year     INTEGER NOT NULL,
            headcount INTEGER NOT NULL,
            FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
        );
        """
    )
    conn.commit()


def _populate_departments(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT INTO departments (dept_id, name, is_active) VALUES (?, ?, ?);",
        DEPARTMENTS,
    )
    conn.commit()


def _populate_headcounts(conn: sqlite3.Connection):
    records = []
    for year, mapping in DEPT_COUNTS.items():
        for dept_id, headcount in mapping.items():
            # Insert only if the department existed for that year (>0 headcount)
            records.append((dept_id, year, headcount))
    conn.executemany(
        """
        INSERT INTO dept_employee_counts (dept_id, year, headcount)
        VALUES (?, ?, ?);
        """,
        records,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    _remove_if_exists(args.output)
    conn = sqlite3.connect(args.output)

    try:
        _create_schema(conn)
        _populate_departments(conn)
        _populate_headcounts(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
