import argparse
import sqlite3
import random
import datetime
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate SQLite database than the initial generator so that the
answer to the target question is still attainable but buried behind several
joins and plenty of irrelevant data.

High-level schema
=================
1. fiscal_periods
      id INTEGER  PK
      label TEXT  – e.g. "2017", "2016_transition"
      start_date DATE
      end_date   DATE
      period_type TEXT – "normal" | "transition" | etc.

2. award_types
      id INTEGER PK
      name TEXT – "restricted stock", "performance units", "stock options", …

3. vested_award_facts
      id INTEGER PK
      fiscal_period_id INTEGER   FK → fiscal_periods.id
      award_type_id    INTEGER   FK → award_types.id
      fair_value REAL             – value in millions USD

4. noise_transactions        (a heavy distracting table)
5. hr_employees              (irrelevant HR master data)
6. hr_employee_awards        (irrelevant link table)

The answer (percentage change from the 2016 fiscal transition period to 2017
for the *combined* value of restricted stock + performance units) can be
recovered by summing rows in vested_award_facts that correspond to those two
award types for each period.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

###############################
# Schema helpers              #
###############################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            period_type TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS award_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vested_award_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            award_type_id INTEGER NOT NULL,
            fair_value REAL NOT NULL,  -- in millions USD
            FOREIGN KEY (fiscal_period_id) REFERENCES fiscal_periods(id),
            FOREIGN KEY (award_type_id)   REFERENCES award_types(id)
        );
        """
    )

    # --- noisy / irrelevant tables ---
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noise_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date DATE,
            amount REAL,
            counterparty TEXT,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hr_employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_no TEXT,
            name TEXT,
            dept TEXT,
            hire_date DATE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS hr_employee_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            award_type_id INTEGER,
            award_date DATE,
            shares INTEGER,
            FOREIGN KEY (employee_id)  REFERENCES hr_employees(id),
            FOREIGN KEY (award_type_id) REFERENCES award_types(id)
        );
        """
    )

    conn.commit()

###############################
# Population helpers          #
###############################

def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Fiscal periods (only the handful we need + some extra red-herrings)
    periods: List[Tuple[str, str, str, str]] = [
        ("2013", "2012-06-01", "2013-05-31", "normal"),
        ("2014", "2013-06-01", "2014-05-31", "normal"),
        ("2015", "2014-06-01", "2015-05-31", "normal"),
        ("2016", "2015-06-01", "2016-05-31", "normal"),
        ("2016_transition", "2016-06-01", "2016-12-31", "transition"),
        ("2017", "2017-01-01", "2017-12-31", "normal"),
        ("2018", "2018-01-01", "2018-12-31", "normal"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_periods (label, start_date, end_date, period_type) VALUES (?,?,?,?);",
        periods,
    )

    # Award types
    award_types = [
        ("restricted stock",),
        ("performance units",),
        ("stock options",),
        ("phantom shares",),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO award_types (name) VALUES (?);",
        award_types,
    )

    conn.commit()


def _get_id(conn: sqlite3.Connection, table: str, key_col: str, value: str) -> int:
    cur = conn.execute(f"SELECT id FROM {table} WHERE {key_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"{value} not found in {table}")
    return int(row[0])


def populate_core_facts(conn: sqlite3.Connection):
    """Insert factual fair-value figures split by award type so that their sum for
    the two award types of interest equals the real-world numbers that the task
    is based on.
    """
    cur = conn.cursor()

    # Helper IDs
    rs_id = _get_id(conn, "award_types", "name", "restricted stock")
    pu_id = _get_id(conn, "award_types", "name", "performance units")
    so_id = _get_id(conn, "award_types", "name", "stock options")

    periods_dict = {}
    cur.execute("SELECT id, label FROM fiscal_periods;")
    for pid, label in cur.fetchall():
        periods_dict[label] = pid

    # Core numbers (in millions).  Values for RS + PU must add up to the real totals.
    core_data: List[Tuple[str, str, float]] = [
        ("2014", "restricted stock", 12.5),
        ("2014", "performance units", 10.22),
        ("2014", "stock options", 5.0),

        ("2015", "restricted stock", 8.7),
        ("2015", "performance units", 6.3),
        ("2015", "stock options", 4.5),

        ("2016", "restricted stock", 9.6),
        ("2016", "performance units", 7.8),
        ("2016", "stock options", 4.9),

        # Transition period 2016: RS + PU must equal 20.0
        ("2016_transition", "restricted stock", 11.2),
        ("2016_transition", "performance units", 8.8),
        ("2016_transition", "stock options", 6.1),

        # 2017 normal fiscal year: RS + PU must equal 33.7
        ("2017", "restricted stock", 18.5),
        ("2017", "performance units", 15.2),
        ("2017", "stock options", 7.7),

        # 2018 – irrelevant but adds noise
        ("2018", "restricted stock", 14.1),
        ("2018", "performance units", 11.4),
        ("2018", "stock options", 8.0),
    ]

    rows_to_insert: List[Tuple[int, int, float]] = []
    for period_label, award_name, value in core_data:
        period_id = periods_dict[period_label]
        if award_name == "restricted stock":
            award_id = rs_id
        elif award_name == "performance units":
            award_id = pu_id
        else:
            award_id = so_id
        rows_to_insert.append((period_id, award_id, value))

    cur.executemany(
        "INSERT INTO vested_award_facts (fiscal_period_id, award_type_id, fair_value) VALUES (?,?,?);",
        rows_to_insert,
    )
    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection, n_txn: int = 8000, n_emp: int = 500):
    """Fill the distracting tables so that the DB becomes much larger."""
    cur = conn.cursor()

    # noise_transactions
    start_date = datetime.date(2012, 1, 1)
    for _ in range(n_txn):
        delta = datetime.timedelta(days=random.randint(0, 365 * 10))
        txn_date = start_date + delta
        amount = round(random.uniform(-20_000_000, 20_000_000), 2)
        counterparty = random.choice(["ACME", "Globex", "Initech", "Umbrella", "Stark", "Wayne" ])
        description = random.choice([
            "Consulting fees", "Hardware purchase", "Intercompany loan", "Royalty payment",
            "Travel expense reimbursement", "Insurance premium", "FX hedge" ])
        cur.execute(
            "INSERT INTO noise_transactions (txn_date, amount, counterparty, description) VALUES (?,?,?,?);",
            (txn_date.isoformat(), amount, counterparty, description),
        )

    # hr_employees & hr_employee_awards
    first_names = ["Alex", "Jamie", "Morgan", "Taylor", "Jordan"]
    last_names = ["Smith", "Johnson", "Lee", "Brown", "Garcia", "Miller"]
    depts = ["Finance", "HR", "Engineering", "Sales"]

    employee_ids = []
    for i in range(n_emp):
        emp_no = f"E{i:05d}"
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        dept = random.choice(depts)
        hire_date = datetime.date(2000, 1, 1) + datetime.timedelta(days=random.randint(0, 7000))
        cur.execute(
            "INSERT INTO hr_employees (employee_no, name, dept, hire_date) VALUES (?,?,?,?);",
            (emp_no, name, dept, hire_date.isoformat()),
        )
        employee_ids.append(cur.lastrowid)

    # Random awards links (pure noise)
    rs_id = _get_id(conn, "award_types", "name", "restricted stock")
    pu_id = _get_id(conn, "award_types", "name", "performance units")
    so_id = _get_id(conn, "award_types", "name", "stock options")
    award_ids = [rs_id, pu_id, so_id]

    for _ in range(n_emp * 3):
        emp_id = random.choice(employee_ids)
        award_type_id = random.choice(award_ids)
        award_delta = datetime.timedelta(days=random.randint(0, 365*5))
        award_date = datetime.date(2013, 1, 1) + award_delta
        shares = random.randint(100, 5000)
        cur.execute(
            "INSERT INTO hr_employee_awards (employee_id, award_type_id, award_date, shares) VALUES (?,?,?,?);",
            (emp_id, award_type_id, award_date.isoformat(), shares),
        )

    conn.commit()

###############################
# Orchestrator                #
###############################

def build_database(db_path: str = DB_DEFAULT_PATH):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    populate_reference_tables(conn)
    populate_core_facts(conn)
    populate_noise_tables(conn, n_txn=8000, n_emp=500)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Where to save the SQLite database")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
