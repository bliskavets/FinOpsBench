import argparse
import random
import sqlite3
from pathlib import Path
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This script creates a *much* richer SQLite database than the minimal
version produced in step-2.  The goal is to make the environment more
realistic (and therefore harder for an agent) while **keeping the data
required for the target question intact**.

Schema (summary)
================
1. companies
   – company_id  INTEGER  PK
   – name        TEXT UNIQUE
   – sector      TEXT

2. company_employee_snapshot
   – snapshot_id INTEGER PK
   – company_id  INTEGER  FK → companies
   – snapshot_date DATE
   – total_employees INTEGER

3. unions
   – union_id INTEGER PK
   – name     TEXT UNIQUE

4. union_contracts   (static contract meta-data)
   – contract_id INTEGER PK
   – company_id  INTEGER FK → companies
   – union_id    INTEGER FK → unions
   – contract_start DATE
   – contract_end   DATE
   – employees_at_agreement INTEGER   (head-count when contract signed)

5. union_employee_snapshot (dynamic per-date union head-count)
   – id INTEGER PK
   – company_id  INTEGER FK → companies
   – union_id    INTEGER FK → unions
   – snapshot_date DATE
   – employees   INTEGER

6. departments (irrelevant noise for the current task)
   – dept_id  INTEGER PK
   – company_id INTEGER FK → companies
   – dept_name TEXT
   – manager   TEXT

7. department_headcount_snapshot (more noise)
   – id INTEGER PK
   – dept_id INTEGER FK → departments
   – snapshot_date DATE
   – employees INTEGER

Populated data
==============
• Real data that matters
    ONEOK – snapshot 2009-01-31 – 4 742 employees
    International Brotherhood of Electrical Workers (IBEW)
    -> 312 employees at ONEOK on 2009-01-31.

• Decoy / distractor data
    – Multiple additional companies (AlphaCorp, BetaEnergy, …) with
      dozens of snapshots across various dates.
    – Many other unions, some that also exist at ONEOK but on different
      dates or with different employee counts.
    – Department level tables populated with random values that are not
      needed for answering the target question but could confuse an
      LLM-agent if it tries to explore the DB indiscriminately.
"""

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            sector       TEXT
        );

        CREATE TABLE IF NOT EXISTS company_employee_snapshot (
            snapshot_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            snapshot_date   DATE    NOT NULL,
            total_employees INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE IF NOT EXISTS unions (
            union_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS union_contracts (
            contract_id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id           INTEGER NOT NULL,
            union_id             INTEGER NOT NULL,
            contract_start       DATE NOT NULL,
            contract_end         DATE NOT NULL,
            employees_at_agreement INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id),
            FOREIGN KEY(union_id)   REFERENCES unions(union_id)
        );

        CREATE TABLE IF NOT EXISTS union_employee_snapshot (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            union_id      INTEGER NOT NULL,
            snapshot_date DATE NOT NULL,
            employees     INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id),
            FOREIGN KEY(union_id)   REFERENCES unions(union_id)
        );

        -- 100 % noise below -------------------------------------------------
        CREATE TABLE IF NOT EXISTS departments (
            dept_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            dept_name  TEXT NOT NULL,
            manager    TEXT,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE IF NOT EXISTS department_headcount_snapshot (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_id       INTEGER NOT NULL,
            snapshot_date DATE NOT NULL,
            employees     INTEGER NOT NULL,
            FOREIGN KEY(dept_id) REFERENCES departments(dept_id)
        );
        """
    )

    conn.commit()


def _random_date(start_year: int = 2007, end_year: int = 2012) -> str:
    """Return random ISO date between Jan-01 of start_year and Dec-31 of end_year."""
    start = date(start_year, 1, 1).toordinal()
    end = date(end_year, 12, 31).toordinal()
    return date.fromordinal(random.randint(start, end)).isoformat()


def populate_companies_and_snapshots(conn: sqlite3.Connection):
    cur = conn.cursor()

    companies = [
        ("ONEOK", "Energy"),
        ("AlphaCorp", "Manufacturing"),
        ("BetaEnergy", "Energy"),
        ("GammaHealth", "Healthcare"),
    ]
    cur.executemany("INSERT OR IGNORE INTO companies (name, sector) VALUES (?, ?)", companies)

    # Map of company name → id
    cur.execute("SELECT company_id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # --- Insert the true snapshot for the question ---
    oneok_id = company_id_map["ONEOK"]
    cur.execute(
        """
        INSERT INTO company_employee_snapshot (company_id, snapshot_date, total_employees)
        VALUES (?, ?, ?)
        """,
        (oneok_id, "2009-01-31", 4742),
    )

    # --- Generate a lot of decoy snapshots for all companies ---
    for name, cid in company_id_map.items():
        # 10 random snapshots for each
        for _ in range(10):
            # Skip the real ONEOK 2009-01-31 snapshot to avoid duplicate
            rnd_date = _random_date()
            if name == "ONEOK" and rnd_date == "2009-01-31":
                continue
            total = random.randint(3000, 12000)
            cur.execute(
                "INSERT INTO company_employee_snapshot (company_id, snapshot_date, total_employees) VALUES (?, ?, ?)",
                (cid, rnd_date, total),
            )

    conn.commit()


def populate_unions_and_contracts(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Universe of unions
    union_names = [
        "International Brotherhood of Electrical Workers",
        "United Steelworkers of America",
        "International Union of Operating Engineers",
        "Teamsters",
        "American Federation of Teachers",
        "National Nurses United",
        "Service Employees International Union",
    ]
    cur.executemany("INSERT OR IGNORE INTO unions (name) VALUES (?)", [(n,) for n in union_names])

    # Build lookup dict
    cur.execute("SELECT union_id, name FROM unions")
    union_id_map = {name: uid for uid, name in cur.fetchall()}

    # Company IDs
    cur.execute("SELECT company_id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # ---------   Insert REAL contract & snapshot for the task   ---------
    oneok_id = company_id_map["ONEOK"]
    ibew_id = union_id_map["International Brotherhood of Electrical Workers"]

    # Real contract
    cur.execute(
        """
        INSERT INTO union_contracts
            (company_id, union_id, contract_start, contract_end, employees_at_agreement)
        VALUES (?, ?, ?, ?, ?)
        """,
        (oneok_id, ibew_id, "2007-07-01", "2010-06-30", 312),
    )

    # Real union employee snapshot 2009-01-31 – 312 employees
    cur.execute(
        """
        INSERT INTO union_employee_snapshot (company_id, union_id, snapshot_date, employees)
        VALUES (?, ?, ?, ?)
        """,
        (oneok_id, ibew_id, "2009-01-31", 312),
    )

    # -------------  Generate many fake contracts & snapshots -------------
    random_unions = list(union_id_map.values())
    random_companies = list(company_id_map.values())

    for _ in range(150):  # lots of noise rows
        cid = random.choice(random_companies)
        uid = random.choice(random_unions)
        start_year = random.randint(2006, 2011)
        contract_start = date(start_year, random.randint(1, 12), random.randint(1, 28))
        # 1-3 year contracts
        contract_end = contract_start + timedelta(days=365 * random.randint(1, 3))
        employees_agree = random.randint(10, 1200)

        cur.execute(
            "INSERT INTO union_contracts (company_id, union_id, contract_start, contract_end, employees_at_agreement)"
            " VALUES (?, ?, ?, ?, ?)",
            (cid, uid, contract_start.isoformat(), contract_end.isoformat(), employees_agree),
        )

        # Create some snapshots (0–4 per contract)
        for _ in range(random.randint(0, 4)):
            snap_date = _random_date()
            employees_now = max(1, int(employees_agree * random.uniform(0.8, 1.2)))
            cur.execute(
                "INSERT INTO union_employee_snapshot (company_id, union_id, snapshot_date, employees)"
                " VALUES (?, ?, ?, ?)",
                (cid, uid, snap_date, employees_now),
            )

    conn.commit()


def populate_departments_noise(conn: sqlite3.Connection):
    """Create lots of irrelevant department-level noise data."""
    cur = conn.cursor()

    dept_names = [
        "Accounting",
        "Marketing",
        "Engineering",
        "HR",
        "R&D",
        "Sales",
        "Operations",
        "Legal",
    ]

    # Fetch all companies
    cur.execute("SELECT company_id FROM companies")
    company_ids = [row[0] for row in cur.fetchall()]

    for cid in company_ids:
        # between 3 and 7 departments per company
        for _ in range(random.randint(3, 7)):
            dname = random.choice(dept_names) + f" {random.randint(1, 99)}"
            manager = f"Mgr_{random.randint(1000, 9999)}"
            cur.execute(
                "INSERT INTO departments (company_id, dept_name, manager) VALUES (?, ?, ?)",
                (cid, dname, manager),
            )
            dept_id = cur.lastrowid
            # department head-count snapshots
            for _ in range(random.randint(1, 8)):
                cur.execute(
                    "INSERT INTO department_headcount_snapshot (dept_id, snapshot_date, employees) VALUES (?, ?, ?)",
                    (dept_id, _random_date(), random.randint(3, 400)),
                )

    conn.commit()


def build_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Overwrite any existing DB to keep things deterministic between runs
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_companies_and_snapshots(conn)
        populate_unions_and_contracts(conn)
        populate_departments_noise(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite DB to create.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
