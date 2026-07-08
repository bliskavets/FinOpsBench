import argparse
import sqlite3
from pathlib import Path
from datetime import datetime
import random

###############################################
# Synthetic DB Generator – Augmented Version  #
###############################################
#  This script builds a richer sqlite database that models
#  retirement-related plans, their anticipated benefit payments
#  (both yearly and multi-year buckets) plus a handful of
#  completely unrelated tables meant to distract an agent.
#
#  The facts that are really needed to answer the question are
#  still present – they are just "hidden" behind a more
#  elaborate schema.
################################################


###############################################
# Helper functions
###############################################

def ensure_parent_dir(path: Path):
    path.expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def execute_many(conn: sqlite3.Connection, sql: str, data):
    conn.executemany(sql, data)
    conn.commit()


###############################################
# Schema creation
###############################################

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* Primary table describing pension / benefit plans */
        CREATE TABLE IF NOT EXISTS plans (
            plan_id       INTEGER PRIMARY KEY,
            plan_name     TEXT NOT NULL,
            plan_type     TEXT,
            created_at    TEXT DEFAULT (datetime('now'))
        );

        /* A coarse grained table: one row can cover a single year OR a multi-year bucket  */
        CREATE TABLE IF NOT EXISTS payment_periods (
            period_id       INTEGER PRIMARY KEY,
            plan_id         INTEGER NOT NULL,
            label           TEXT NOT NULL,           -- e.g. "2015"  or  "2016-2020"
            start_year      INTEGER NOT NULL,
            end_year        INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );

        /* Fine-grained yearly anticipated payments (these are NOT needed but add complexity) */
        CREATE TABLE IF NOT EXISTS yearly_payments (
            payment_id      INTEGER PRIMARY KEY,
            plan_id         INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );

        /**********  Noise / distraction tables (never used) ***********/
        CREATE TABLE IF NOT EXISTS employee_profiles (
            employee_id INTEGER PRIMARY KEY,
            name        TEXT,
            department  TEXT,
            hire_date   TEXT
        );

        CREATE TABLE IF NOT EXISTS contribution_records (
            record_id     INTEGER PRIMARY KEY,
            employee_id   INTEGER,
            plan_id       INTEGER,
            year          INTEGER,
            contribution_millions REAL,
            FOREIGN KEY(employee_id) REFERENCES employee_profiles(employee_id),
            FOREIGN KEY(plan_id)     REFERENCES plans(plan_id)
        );
        """
    )
    conn.commit()


###############################################
# Data population
###############################################

def populate_core_data(conn: sqlite3.Connection):
    """Populate the minimum data required to answer the question."""
    # 1. Insert a single retirement plan we care about
    conn.execute(
        "INSERT OR IGNORE INTO plans(plan_id, plan_name, plan_type) VALUES (1, 'Retirement Benefit Plan', 'Defined Benefit')"
    )

    # 2. Insert coarse-grained rows (this is what the correct tools will eventually read)
    payment_period_rows = [
        # label, start_year, end_year, amount
        (1, '2011',       2011, 2011, 7.2),
        (1, '2012',       2012, 2012, 8.2),
        (1, '2013',       2013, 2013, 8.6),
        (1, '2014',       2014, 2014, 9.5),
        (1, '2015',       2015, 2015, 10.0),
        (1, '2016-2020',  2016, 2020, 62.8),
    ]
    execute_many(
        conn,
        """
        INSERT INTO payment_periods(plan_id, label, start_year, end_year, amount_millions)
        VALUES (?, ?, ?, ?, ?)""",
        payment_period_rows,
    )

    # 3. Insert the detailed yearly anticipated payments for extra complexity
    detailed_rows = []

    # Years 2011-2015 are single rows, amounts equal the coarse row (because 1-to-1)
    yearly_amounts = {
        2011: 7.2,
        2012: 8.2,
        2013: 8.6,
        2014: 9.5,
        2015: 10.0,
    }

    # For 2016-2020 we create synthetic amounts that sum to 62.8 (keep two decimals)
    amounts_2016_2020 = [12.3, 12.5, 12.6, 12.7, 12.7]  # sum = 62.8
    for i, year in enumerate(range(2016, 2021)):
        yearly_amounts[year] = amounts_2016_2020[i]

    for year, amt in yearly_amounts.items():
        detailed_rows.append((1, year, amt))

    execute_many(
        conn,
        "INSERT INTO yearly_payments(plan_id, year, amount_millions) VALUES (?, ?, ?)",
        detailed_rows,
    )


def populate_noise(conn: sqlite3.Connection, num_employees: int = 50):
    """Fill the noise / distraction tables with random, irrelevant data."""
    # Random employees
    depts = ["Finance", "HR", "Tech", "Marketing", "Legal"]
    employees = []
    for emp_id in range(1, num_employees + 1):
        name = f"Employee_{emp_id:03d}"
        department = random.choice(depts)
        # random hire date between 1995 and 2020
        year = random.randint(1995, 2020)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        hire_date = datetime(year, month, day).strftime("%Y-%m-%d")
        employees.append((emp_id, name, department, hire_date))

    execute_many(
        conn,
        "INSERT INTO employee_profiles(employee_id, name, department, hire_date) VALUES (?, ?, ?, ?)",
        employees,
    )

    # Random contribution records (completely unrelated to benefit payments)
    contribution_rows = []
    for _ in range(num_employees * 3):  # each employee ~3 contribution rows
        employee_id = random.randint(1, num_employees)
        year = random.randint(2010, 2020)
        amount = round(random.uniform(0.1, 2.0), 2)  # millions
        contribution_rows.append((employee_id, 1, year, amount))

    execute_many(
        conn,
        "INSERT INTO contribution_records(employee_id, plan_id, year, contribution_millions) VALUES (?, ?, ?, ?)",
        contribution_rows,
    )


###############################################
# Main entry point
###############################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database for testing.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the sqlite database",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    ensure_parent_dir(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
