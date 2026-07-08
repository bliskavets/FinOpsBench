import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a "richer" synthetic finance database that still allows the
percentage change in non-vested RSUs between 2012-12-31 and 2013-12-31 to be
derived, but introduces additional tables, rows and potential distractions so
that an agent must follow a multi-hop reasoning chain to obtain the answer.

Schema Overview
===============
1. nonvested_snapshot
   ------------------
   Snapshots of total company-wide non-vested RSUs at various dates.
     id                INTEGER PRIMARY KEY AUTOINCREMENT
     snapshot_date      TEXT    -- ISO date string (YYYY-MM-DD)
     count_thousands    INTEGER -- total non-vested RSUs at that date (in k)

2. rsu_grants
   -----------
   Individual RSU grants to employees (noise – not required for the answer).
     grant_id          INTEGER PRIMARY KEY AUTOINCREMENT
     employee_id       INTEGER
     grant_date        TEXT (YYYY-MM-DD)
     quantity_thousands INTEGER

3. rsu_vesting
   ------------
   Vesting events of previously granted RSUs (noise).
     vest_id           INTEGER PRIMARY KEY AUTOINCREMENT
     employee_id       INTEGER
     vest_date         TEXT (YYYY-MM-DD)
     quantity_thousands INTEGER

4. employees
   ----------
   Minimal employee dimension table (noise).
     employee_id       INTEGER PRIMARY KEY AUTOINCREMENT
     name              TEXT

Only the first table (nonvested_snapshot) is strictly necessary to compute the
required percentage change, but the presence of the other tables – each with
plenty of rows – increases the search space for an autonomous agent.
"""

# Constants holding the canonical counts we care about
DEC31_2012_COUNT = 4822  # in thousands
DEC31_2013_COUNT = 3859  # in thousands


def build_database(db_path: str):
    # Blow away an existing file so re-generation produces identical output.
    if os.path.exists(db_path):
        os.remove(db_path)

    random.seed(42)  # deterministic noise data

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE nonvested_snapshot (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_date TEXT NOT NULL UNIQUE,
            count_thousands INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE employees (
            employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rsu_grants (
            grant_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            grant_date TEXT NOT NULL,
            quantity_thousands INTEGER NOT NULL,
            FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rsu_vesting (
            vest_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            vest_date TEXT NOT NULL,
            quantity_thousands INTEGER NOT NULL,
            FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate the authoritative snapshot data (truth we will need)
    # ------------------------------------------------------------------
    snapshot_rows = [
        ("2011-12-31", 5000),  # decoy but plausible
        ("2012-03-31", 4950),
        ("2012-06-30", 4900),
        ("2012-09-30", 4850),
        ("2012-12-31", DEC31_2012_COUNT),  # 4822 – important
        ("2013-03-31", 4600),
        ("2013-06-30", 4200),
        ("2013-09-30", 4000),
        ("2013-12-31", DEC31_2013_COUNT),  # 3859 – important
        ("2014-12-31", 3900),  # another decoy year
    ]
    cur.executemany(
        "INSERT INTO nonvested_snapshot (snapshot_date, count_thousands) VALUES (?, ?);",
        snapshot_rows,
    )

    # ------------------------------------------------------------------
    # Generate noise data for employees and their grant / vest activity
    # ------------------------------------------------------------------
    NUM_EMPLOYEES = 120
    FIRST_NAMES = [
        "Alice",
        "Bob",
        "Charlie",
        "Diana",
        "Edward",
        "Fiona",
        "George",
        "Helen",
        "Ian",
        "Jane",
    ]
    LAST_NAMES = [
        "Smith",
        "Johnson",
        "Williams",
        "Brown",
        "Jones",
        "Garcia",
        "Miller",
        "Davis",
        "Rodriguez",
        "Martinez",
    ]

    # Insert employees
    employees = [
        (
            f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
        )
        for _ in range(NUM_EMPLOYEES)
    ]
    cur.executemany("INSERT INTO employees (name) VALUES (?);", employees)

    # Helper to pick random date within a range
    def random_date(start: datetime, end: datetime) -> str:
        delta_days = (end - start).days
        random_offset = random.randint(0, delta_days)
        return (start + timedelta(days=random_offset)).strftime("%Y-%m-%d")

    # Dates spanning 2012-2014 for noise
    start_date = datetime(2012, 1, 1)
    end_date = datetime(2014, 12, 31)

    # Insert random grants and vesting events
    grant_rows = []
    vest_rows = []
    for employee_id in range(1, NUM_EMPLOYEES + 1):
        # Each employee gets between 2 and 5 grants across the period
        for _ in range(random.randint(2, 5)):
            grant_rows.append(
                (
                    employee_id,
                    random_date(start_date, end_date),
                    random.randint(1, 50),  # 1-50k RSUs
                )
            )
        # Vesting events – slightly fewer per employee
        for _ in range(random.randint(1, 4)):
            vest_rows.append(
                (
                    employee_id,
                    random_date(start_date, end_date),
                    random.randint(1, 40),
                )
            )

    cur.executemany(
        "INSERT INTO rsu_grants (employee_id, grant_date, quantity_thousands) VALUES (?,?,?);",
        grant_rows,
    )

    cur.executemany(
        "INSERT INTO rsu_vesting (employee_id, vest_date, quantity_thousands) VALUES (?,?,?);",
        vest_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database with richer schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()