import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------

This augmented generator produces a richer SQLite database that still
encodes the information required to answer the question:
    "What is the percent change of benefits expected to be paid between 2017 and 2018?"

The original, minimal schema stored one row per *year* in a single table.
Here we de-normalise that information into multiple related tables so that
retrieving the correct values requires a (simple) join and an aggregation
(sum across all relevant plans).

Additional unrelated tables are included to increase noise for an agentic
model. None of these extra tables are needed to derive the final answer,
but they mimic a realistic financial-report environment.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Core tables – these are relevant to the task
    # -------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS benefit_payments;
        DROP TABLE IF EXISTS plans;
        
        /* plan catalog: each benefit plan the company operates */
        CREATE TABLE plans (
            plan_id         INTEGER PRIMARY KEY,
            name            TEXT    NOT NULL,
            include_in_total INTEGER NOT NULL   -- 1 == include in headline total
        );

        /* yearly cash outflow expectations per plan */
        CREATE TABLE benefit_payments (
            year            INTEGER NOT NULL,
            plan_id         INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            PRIMARY KEY (year, plan_id),
            FOREIGN KEY (plan_id) REFERENCES plans (plan_id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Distraction / noise tables – not required for the answer
    # -------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS stock_repurchase;
        CREATE TABLE stock_repurchase (
            year            INTEGER PRIMARY KEY,
            shares_million  REAL,
            cost_million_usd REAL
        );

        DROP TABLE IF EXISTS employee_contributions;
        CREATE TABLE employee_contributions (
            year            INTEGER,
            country         TEXT,
            employee_match_million REAL,
            profit_share_million  REAL,
            PRIMARY KEY (year, country)
        );
        """
    )

    conn.commit()


def insert_plans(cur: sqlite3.Cursor):
    plans: List[Tuple[int, str, int]] = [
        (1, "Retirement_Plan_A", 1),   # Included in total
        (2, "Retirement_Plan_B", 1),   # Included in total
        (3, "Deferred_Compensation", 0),  # Excluded from total headline figure
    ]
    cur.executemany(
        "INSERT INTO plans (plan_id, name, include_in_total) VALUES (?, ?, ?);",
        plans,
    )


def insert_benefit_payments(cur: sqlite3.Cursor):
    # Helper to add rows
    def add(year: int, plan_id: int, amt: float):
        cur.execute(
            "INSERT INTO benefit_payments (year, plan_id, amount_millions) VALUES (?, ?, ?);",
            (year, plan_id, amt),
        )

    # -------------------------------------------------------------------
    # Ground-truth numbers (the ones the agent ultimately needs):
    #   • 2017 total to be 4.5 (2.4 + 2.1)
    #   • 2018 total to be 4.0 (2.1 + 1.9)
    # -------------------------------------------------------------------
    add(2017, 1, 2.4)
    add(2017, 2, 2.1)
    add(2017, 3, 0.5)   # noise – not counted in headline total

    add(2018, 1, 2.1)
    add(2018, 2, 1.9)
    add(2018, 3, 0.6)   # noise

    # Add several more years to increase table size / complexity
    extra_years = {
        2019: (2.0, 2.0, 0.7),
        2020: (2.3, 2.3, 0.8),
        2021: (2.2, 2.3, 0.9),
        2022: (2.5, 2.4, 1.0),
        2023: (2.6, 2.5, 1.1),
        2024: (2.4, 2.4, 1.2),
        2025: (2.7, 2.7, 1.3),
    }
    for yr, (a, b, c) in extra_years.items():
        add(yr, 1, a)
        add(yr, 2, b)
        add(yr, 3, c)


def insert_noise_tables(cur: sqlite3.Cursor):
    # Populate stock repurchase with some plausible-looking but irrelevant data
    repurchases = [
        (2014, 4.4, 300.9),
        (2015, 2.6, 280.1),
        (2016, 7.3, 662.3),
    ]
    cur.executemany(
        "INSERT INTO stock_repurchase (year, shares_million, cost_million_usd) VALUES (?, ?, ?);",
        repurchases,
    )

    # Dummy contribution data for noise
    contributions = [
        (2014, "US", 12.8, 8.0),
        (2015, "US", 15.3, 8.5),
        (2016, "US", 17.3, 9.0),
        (2016, "PR", 1.2, 0.7),
    ]
    cur.executemany(
        "INSERT INTO employee_contributions (year, country, employee_match_million, profit_share_million) VALUES (?, ?, ?, ?);",
        contributions,
    )


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Relevant tables
    insert_plans(cur)
    insert_benefit_payments(cur)
    # Irrelevant / noise tables
    insert_noise_tables(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database should be stored.",
    )
    args = parser.parse_args()

    main(args.output)
