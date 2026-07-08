import argparse
import sqlite3
from typing import List, Dict

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite database for the executive–compensation
scenario.  The aim is to increase the amount of irrelevant data and to split
key information across multiple tables so that solving the task requires a
longer reasoning chain.

Schema (high-level)
===================
1. executives
   • id          – integer PK
   • name        – text (unique)
   • department  – text (just noise)

2. salary_records
   • id           – integer PK
   • executive_id – FK → executives.id
   • year         – integer (e.g. 2016, 2017, 2018)
   • salary       – integer (annual base salary in whole USD)

Only the 2017 rows in salary_records are relevant for the current question,
but additional years and extra executives are inserted to distract a model.
"""

# ---------------------------------------------------------------------------
# Ground-truth data for the TEN executives that appear in the original table
# ---------------------------------------------------------------------------
TRUE_EXECUTIVES: List[Dict] = [
    {"name": "a . christopher bakken iii", "2017_salary": 620125},
    {"name": "marcus v . brown", "2017_salary": 630000},
    {"name": "leo p . denault", "2017_salary": 1230000},
    {"name": "haley r . fisackerly", "2017_salary": 355300},
    {"name": "andrew s . marsh", "2017_salary": 600000},
    {"name": "phillip r . may jr .", "2017_salary": 366150},
    {"name": "sallie t . rainer", "2017_salary": 328275},
    {"name": "charles l . rice jr .", "2017_salary": 286424},
    {"name": "richard c . riley", "2017_salary": 344200},
    {"name": "roderick k . west", "2017_salary": 675598},
]

# ---------------------------------------------------------------------------
# Additional dummy executives with *very* high salaries – but *not* for 2017.
# Their presence is meant to mislead any algorithm/tool that forgets to filter
# by year.
# ---------------------------------------------------------------------------
NOISE_EXECUTIVES: List[Dict] = [
    {"name": "maximus salaryus", "fake_year": 2018, "salary": 1500000},
    {"name": "ophelia overpaid", "fake_year": 2016, "salary": 1425000},
    {"name": "ignatius inflated", "fake_year": 2019, "salary": 1600000},
]

# Random departments to populate the (mostly irrelevant) column.
DEPARTMENTS = [
    "generation",
    "transmission",
    "nuclear",
    "finance",
    "legal",
    "hr",
]


# =============================================================================
# Helper functions
# =============================================================================

def create_schema(conn: sqlite3.Connection):
    """Create all tables for the augmented DB."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS executives (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            department  TEXT
        );

        CREATE TABLE IF NOT EXISTS salary_records (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            executive_id INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            salary       INTEGER NOT NULL,
            FOREIGN KEY(executive_id) REFERENCES executives(id)
        );
        """
    )
    conn.commit()


def insert_executive(conn: sqlite3.Connection, name: str, department: str) -> int:
    """Insert a row into executives and return the generated PK."""
    cur = conn.execute(
        "INSERT INTO executives (name, department) VALUES (?, ?)", (name, department)
    )
    return cur.lastrowid


def populate_true_data(conn: sqlite3.Connection):
    """Insert the ten real executives and their 2017 salary records, plus some extra years."""
    import random

    for exec_data in TRUE_EXECUTIVES:
        dept = random.choice(DEPARTMENTS)
        exec_id = insert_executive(conn, exec_data["name"], dept)

        # Insert the *relevant* 2017 salary
        conn.execute(
            "INSERT INTO salary_records (executive_id, year, salary) VALUES (?, ?, ?)",
            (exec_id, 2017, exec_data["2017_salary"],),
        )

        # Add two irrelevant years with random (close) salaries to increase noise
        for yr in (2016, 2018):
            delta = random.randint(-20000, 20000)
            noisy_salary = max(100000, exec_data["2017_salary"] + delta)
            conn.execute(
                "INSERT INTO salary_records (executive_id, year, salary) VALUES (?, ?, ?)",
                (exec_id, yr, noisy_salary),
            )

    conn.commit()


def populate_noise_data(conn: sqlite3.Connection):
    """Insert extra executives whose high salaries occur *outside* 2017."""
    import random

    for noise in NOISE_EXECUTIVES:
        dept = random.choice(DEPARTMENTS)
        exec_id = insert_executive(conn, noise["name"], dept)
        conn.execute(
            "INSERT INTO salary_records (executive_id, year, salary) VALUES (?, ?, ?)",
            (exec_id, noise["fake_year"], noise["salary"]),
        )

    conn.commit()


def generate_db(path: str):
    """Top-level orchestration – build the augmented DB at *path*."""
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        populate_true_data(conn)
        populate_noise_data(conn)
        print(f"Augmented synthetic DB successfully generated at '{path}'.")
    finally:
        conn.close()


# =============================================================================
# CLI entry-point
# =============================================================================


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB for the finance multi-hop Q&A task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()
