import argparse
import sqlite3
import os
from datetime import datetime

"""
This augmented synthetic database models benefit payment information in a more
relational / normalized way than the minimal version.  The data that is needed
for the task is still present, but it is now split across three inter-related
 tables and surrounded by additional, irrelevant information to increase the
complexity of the environment.

Schema (SQLite):

1. benefit_plans
    plan_id   INTEGER  PRIMARY KEY
    plan_name TEXT     NOT NULL
    plan_type TEXT     NOT NULL            -- pension, medical, 401k, etc.
    status    TEXT     NOT NULL            -- active / frozen / terminated

2. calendar_years
    year_id   INTEGER  PRIMARY KEY
    fiscal_year INTEGER NOT NULL UNIQUE
    created_at  TEXT     NOT NULL          -- ISO timestamp just for noise

3. plan_payments
    payment_id INTEGER PRIMARY KEY
    plan_id    INTEGER NOT NULL  REFERENCES benefit_plans(plan_id)
    year_id    INTEGER NOT NULL  REFERENCES calendar_years(year_id)
    amount_millions INTEGER NOT NULL

In addition, two more unrelated tables are generated (`investment_returns` and
`salary_growth_assumptions`) to misdirect naive agents – they are not required
for solving the task.
"""

def create_tables(cur):
    # Drop any existing tables so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS plan_payments;
        DROP TABLE IF EXISTS calendar_years;
        DROP TABLE IF EXISTS benefit_plans;
        DROP TABLE IF EXISTS investment_returns;
        DROP TABLE IF EXISTS salary_growth_assumptions;
        """
    )

    # Core tables
    cur.execute(
        """
        CREATE TABLE benefit_plans (
            plan_id    INTEGER PRIMARY KEY,
            plan_name  TEXT    NOT NULL,
            plan_type  TEXT    NOT NULL,
            status     TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE calendar_years (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL UNIQUE,
            created_at  TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_payments (
            payment_id      INTEGER PRIMARY KEY,
            plan_id         INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES benefit_plans(plan_id),
            FOREIGN KEY(year_id) REFERENCES calendar_years(year_id)
        );
        """
    )

    # Distraction / noise tables
    cur.execute(
        """
        CREATE TABLE investment_returns (
            plan_id INTEGER,
            year_id INTEGER,
            return_percentage REAL,
            FOREIGN KEY(plan_id) REFERENCES benefit_plans(plan_id),
            FOREIGN KEY(year_id) REFERENCES calendar_years(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE salary_growth_assumptions (
            assumption_id INTEGER PRIMARY KEY,
            year_id       INTEGER,
            growth_rate   REAL,
            FOREIGN KEY(year_id) REFERENCES calendar_years(year_id)
        );
        """
    )


def seed_calendar_years(cur):
    """Insert calendar years (2015-2026) with timestamps."""
    years = list(range(2015, 2027))
    rows = [
        (y, datetime.utcnow().isoformat(timespec="seconds")) for y in years
    ]
    cur.executemany(
        "INSERT INTO calendar_years (fiscal_year, created_at) VALUES (?, ?);",
        rows,
    )


def seed_benefit_plans(cur):
    plans = [
        ("qualified defined benefit pension plans", "pension", "active"),
        ("retiree medical and life insurance plans", "medical", "active"),
        ("supplemental executive retirement plan", "pension", "frozen"),
        ("401(k) savings plan", "defined contribution", "active"),
        ("post-retirement benefit plan – europe", "pension", "terminated"),
    ]
    cur.executemany(
        "INSERT INTO benefit_plans (plan_name, plan_type, status) VALUES (?, ?, ?);",
        plans,
    )


def _year_id(cur, fiscal_year: int) -> int:
    cur.execute("SELECT year_id FROM calendar_years WHERE fiscal_year = ?;", (fiscal_year,))
    return cur.fetchone()[0]


def _plan_id(cur, plan_name: str) -> int:
    cur.execute("SELECT plan_id FROM benefit_plans WHERE lower(plan_name) = lower(?);", (plan_name,))
    return cur.fetchone()[0]


def seed_plan_payments(cur):
    # Retrieve IDs
    qdbpp_id = _plan_id(cur, "qualified defined benefit pension plans")
    medical_id = _plan_id(cur, "retiree medical and life insurance plans")

    # Helper to build rows easily
    def row(plan_id, year, amount):
        return (plan_id, _year_id(cur, year), amount)

    payment_rows = [
        # Data relevant to the question
        row(qdbpp_id, 2016, 2160),
        row(qdbpp_id, 2017, 2240),
        # Additional years for the same plan (noise)
        row(qdbpp_id, 2018, 2320),
        row(qdbpp_id, 2019, 2410),
        row(qdbpp_id, 2020, 2500),
        # Data for other plans (noise)
        row(medical_id, 2016, 190),
        row(medical_id, 2017, 190),
        row(medical_id, 2018, 200),
    ]

    cur.executemany(
        """
        INSERT INTO plan_payments (plan_id, year_id, amount_millions)
        VALUES (?, ?, ?);
        """,
        payment_rows,
    )

    # Also seed unrelated tables with dummy data for distraction
    cur.execute("SELECT plan_id FROM benefit_plans;")
    all_plan_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT year_id FROM calendar_years;")
    all_year_ids = [r[0] for r in cur.fetchall()]

    import random
    investment_rows = [
        (random.choice(all_plan_ids), random.choice(all_year_ids), round(random.uniform(-0.05, 0.15), 4))
        for _ in range(50)
    ]
    cur.executemany(
        "INSERT INTO investment_returns (plan_id, year_id, return_percentage) VALUES (?, ?, ?);",
        investment_rows,
    )

    salary_rows = [
        (yid, round(random.uniform(0.01, 0.04), 4)) for yid in all_year_ids
    ]
    cur.executemany(
        "INSERT INTO salary_growth_assumptions (year_id, growth_rate) VALUES (?, ?);",
        salary_rows,
    )


def create_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    seed_calendar_years(cur)
    seed_benefit_plans(cur)
    seed_plan_payments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
