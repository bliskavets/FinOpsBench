import argparse
import os
import sqlite3
from random import randint, uniform, choice

###############################################################################
# Synthetic DB *augmented* version
# --------------------------------
# This script builds a richer SQLite database than the minimal variant created
# by `synthetic_db_generator.py`.  The path to the answer (ratio of RSRS to
# RPSRS unrecognised compensation expense for 2011-12-31) is still present but
# now hidden among extra tables/rows so that an agent must perform multi-hop
# reasoning.
###############################################################################

def create_augmented_database(db_path: str) -> None:
    """Create the augmented SQLite database at `db_path`. The file is **over-
    written** if it already exists."""

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* --------------------------------------------------------------
           Dimension tables
        --------------------------------------------------------------*/
        CREATE TABLE reporting_period (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT UNIQUE NOT NULL            -- ISO date (YYYY-MM-DD)
        );

        CREATE TABLE award_type (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            code     TEXT UNIQUE NOT NULL,             -- canonical identifier
            name     TEXT NOT NULL,
            category TEXT NOT NULL                     -- RSRS, RPSRS, OPTIONS…
        );

        /* --------------------------------------------------------------
           Fact tables (only *unrecognised* is actually relevant)        
        --------------------------------------------------------------*/
        CREATE TABLE unrecognized_compensation (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL REFERENCES reporting_period(id),
            award_id        INTEGER NOT NULL REFERENCES award_type(id),
            amount_million  REAL    NOT NULL
        );

        /*  Extra (noise) tables  */
        CREATE TABLE recognized_compensation (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL REFERENCES reporting_period(id),
            award_id        INTEGER NOT NULL REFERENCES award_type(id),
            amount_million  REAL    NOT NULL
        );

        CREATE TABLE employee (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_no TEXT UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            department  TEXT NOT NULL
        );

        CREATE TABLE grant_allocation (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL REFERENCES employee(id),
            award_id    INTEGER NOT NULL REFERENCES award_type(id),
            granted     INTEGER NOT NULL,      -- units/options granted
            grant_date  TEXT    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    periods = [
        "2009-12-31",
        "2010-12-31",
        "2011-12-31",
        "2012-12-31",
    ]
    cur.executemany("INSERT INTO reporting_period(as_of_date) VALUES (?)", [(p,) for p in periods])

    award_rows = [
        ("RSRS2009", "2009 Restricted Stock Rights", "RSRS"),
        ("RSRS2010", "2010 Restricted Stock Rights", "RSRS"),
        ("RSRS2011", "2011 Restricted Stock Rights", "RSRS"),
        ("RPSRS_CONV", "RPSRS converted as part of spin-off", "RPSRS"),
        ("RPSRS2011", "2011 RPSRS grant", "RPSRS"),
        ("OPTIONS2011", "2011 Employee Stock Options", "OPTIONS"),
    ]
    cur.executemany(
        "INSERT INTO award_type(code, name, category) VALUES (?,?,?)",
        award_rows,
    )

    # Helpers to resolve FK IDs
    def get_period_id(date_str: str) -> int:
        (pid,) = cur.execute("SELECT id FROM reporting_period WHERE as_of_date = ?", (date_str,)).fetchone()
        return pid

    def get_award_id(code: str) -> int:
        (aid,) = cur.execute("SELECT id FROM award_type WHERE code = ?", (code,)).fetchone()
        return aid

    # ------------------------------------------------------------------
    # Populate *unrecognized* compensation  (relevant + noisy records)
    # ------------------------------------------------------------------
    records = [
        ("2011-12-31", "RSRS2011", 19.0),  # <- needed for answer
        ("2011-12-31", "RPSRS_CONV", 10.0),  # <- needed for answer
    ]

    # Add many additional (irrelevant) records
    for dt in periods:
        for code, *_ in award_rows:
            if (dt, code) in [(r[0], r[1]) for r in records]:
                continue  # already added critical rows
            records.append((dt, code, round(uniform(0.5, 15.0), 2)))

    # Bulk insert
    for as_of_date, award_code, amt in records:
        cur.execute(
            """
            INSERT INTO unrecognized_compensation(period_id, award_id, amount_million)
            VALUES (?,?,?)
            """,
            (get_period_id(as_of_date), get_award_id(award_code), amt),
        )

    # ------------------------------------------------------------------
    # Populate *recognized* compensation  (pure noise)
    # ------------------------------------------------------------------
    for dt in periods:
        for code, *_ in award_rows:
            cur.execute(
                """
                INSERT INTO recognized_compensation(period_id, award_id, amount_million)
                VALUES (?,?,?)
                """,
                (get_period_id(dt), get_award_id(code), round(uniform(1.0, 25.0), 2)),
            )

    # ------------------------------------------------------------------
    # Populate employees & grant allocations (also noise)
    # ------------------------------------------------------------------
    departments = ["Engineering", "Finance", "HR", "Legal", "Operations"]
    for i in range(1, 51):
        cur.execute(
            "INSERT INTO employee(employee_no, name, department) VALUES (?,?,?)",
            (f"E{i:04d}", f"Employee {i}", choice(departments)),
        )

    employee_ids = [row[0] for row in cur.execute("SELECT id FROM employee").fetchall()]
    award_ids = [row[0] for row in cur.execute("SELECT id FROM award_type").fetchall()]

    for _ in range(300):
        cur.execute(
            "INSERT INTO grant_allocation(employee_id, award_id, granted, grant_date) VALUES (?,?,?,?)",
            (
                choice(employee_ids),
                choice(award_ids),
                randint(10, 500),
                f"{randint(2008, 2012)}-{randint(1, 12):02d}-{randint(1, 28):02d}",
            ),
        )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the RSRS/RPSRS ratio task.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Filesystem path of the SQLite DB to create",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
