import argparse
import sqlite3
from pathlib import Path
from typing import Dict, Tuple, List

"""
Augmented synthetic-database generator
=====================================
This script creates a more elaborate SQLite database than the minimal version
used in the earlier steps.  The purpose of the additional complexity is to
force an agent to reason over several hops and to avoid being able to solve
the task with a single, trivial query.

Schema (all amounts are *thousands* of US dollars)
-------------------------------------------------
companies
    company_id   INTEGER  PRIMARY KEY
    name         TEXT     UNIQUE NOT NULL

benefit_plans
    plan_id      INTEGER  PRIMARY KEY
    company_id   INTEGER  NOT NULL REFERENCES companies(company_id)
    short_name   TEXT     NOT NULL
    category     TEXT     NOT NULL   -- e.g. "multi_employer", "non_qualified"

contributions
    plan_id      INTEGER  REFERENCES benefit_plans(plan_id)
    year         INTEGER
    amount_thousand   INTEGER
    PRIMARY KEY (plan_id, year)

aggregate_contributions   -- *only* the multi-employer contributions per company
    company_id   INTEGER  REFERENCES companies(company_id)
    year         INTEGER
    total_amount_thousand   INTEGER
    PRIMARY KEY (company_id, year)
"""

# ---------------------------------------------------------------------------
# Hard-coded ground-truth figures extracted from the disclosure
# (all values already expressed in THOUSANDS of dollars)
# ---------------------------------------------------------------------------

SLG_MULTI_EMPLOYER = {
    2017: {
        "Pension Plan": 3856,
        "Health Plan": 11426,
        "Other Plans": 1463,
    },
    2016: {
        "Pension Plan": 3979,
        "Health Plan": 11530,
        "Other Plans": 1583,
    },
    2015: {
        "Pension Plan": 2732,
        "Health Plan": 8736,
        "Other Plans": 5716,
    },
}

# Extra SLG plans that are *not* part of the multi-employer disclosure – noise
SLG_NON_ME = {
    2017: {
        "401(k) Match": 729,       # already rounded in the report → 728.782 → 729
        "Deferred Comp": 1600,
    },
    2016: {
        "401(k) Match": 566,
        "Deferred Comp": 1550,
    },
    2015: {
        "401(k) Match": 550,
        "Deferred Comp": 1300,
    },
}

# A second, irrelevant company with its own plans (trap data)
OTHER_CO_MULTI_EMPLOYER = {
    2017: {
        "Pension Plan": 10250,
        "Health Plan": 18000,
        "Other Plans": 2200,
    },
    2016: {
        "Pension Plan": 9800,
        "Health Plan": 17500,
        "Other Plans": 2100,
    },
    2015: {
        "Pension Plan": 9500,
        "Health Plan": 17000,
        "Other Plans": 2000,
    },
}


def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -- Drop & recreate all tables to make the generator idempotent ---------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS aggregate_contributions;
        DROP TABLE IF EXISTS contributions;
        DROP TABLE IF EXISTS benefit_plans;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE benefit_plans (
            plan_id     INTEGER PRIMARY KEY,
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            short_name  TEXT NOT NULL,
            category    TEXT NOT NULL
        );

        CREATE TABLE contributions (
            plan_id          INTEGER REFERENCES benefit_plans(plan_id),
            year             INTEGER,
            amount_thousand  INTEGER,
            PRIMARY KEY (plan_id, year)
        );

        CREATE TABLE aggregate_contributions (
            company_id            INTEGER REFERENCES companies(company_id),
            year                  INTEGER,
            total_amount_thousand INTEGER,
            PRIMARY KEY (company_id, year)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert companies
    # ------------------------------------------------------------------
    companies = [(1, "SL Green Realty Corp"), (2, "Gotham Office Properties")]
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?)", companies)

    # ------------------------------------------------------------------
    # Helper to insert plans & contributions
    # ------------------------------------------------------------------
    def insert_plan(company_id: int, short_name: str, category: str) -> int:
        cur.execute(
            "INSERT INTO benefit_plans (company_id, short_name, category) VALUES (?, ?, ?)",
            (company_id, short_name, category),
        )
        return cur.lastrowid

    def bulk_insert_contrib(plan_id: int, yearly_dict: Dict[int, int]):
        rows = [(plan_id, yr, amt) for yr, amt in yearly_dict.items()]
        cur.executemany(
            "INSERT INTO contributions (plan_id, year, amount_thousand) VALUES (?, ?, ?)", rows
        )

    # ------------------------------------------------------------------
    # Populate SL Green (company 1)
    # ------------------------------------------------------------------
    slg_plan_ids: Dict[str, int] = {}
    for plan_name in {k for d in SLG_MULTI_EMPLOYER.values() for k in d}:
        pid = insert_plan(1, plan_name, "multi_employer")
        slg_plan_ids[plan_name] = pid

    for plan_name in {k for d in SLG_NON_ME.values() for k in d}:
        pid = insert_plan(1, plan_name, "non_qualified")
        slg_plan_ids[plan_name] = pid

    # Insert contribution rows for SLG
    for plan_name, pid in slg_plan_ids.items():
        yearly_dict: Dict[int, int]
        if plan_name in SLG_MULTI_EMPLOYER[2017]:
            # belongs to ME set
            yearly_dict = {yr: data[plan_name] for yr, data in SLG_MULTI_EMPLOYER.items()}
        else:
            yearly_dict = {yr: data[plan_name] for yr, data in SLG_NON_ME.items()}
        bulk_insert_contrib(pid, yearly_dict)

    # Generate aggregate rows for SLG (only ME plans)
    for yr, data in SLG_MULTI_EMPLOYER.items():
        total = sum(data.values())
        cur.execute(
            "INSERT INTO aggregate_contributions (company_id, year, total_amount_thousand) VALUES (?, ?, ?)",
            (1, yr, total),
        )

    # ------------------------------------------------------------------
    # Populate the second company (company 2) – purely distractive data
    # ------------------------------------------------------------------
    other_plan_ids: Dict[str, int] = {}
    for plan_name in {k for d in OTHER_CO_MULTI_EMPLOYER.values() for k in d}:
        pid = insert_plan(2, plan_name, "multi_employer")
        other_plan_ids[plan_name] = pid

    # Insert contribution rows for the other company
    for plan_name, pid in other_plan_ids.items():
        bulk_insert_contrib(pid, {yr: data[plan_name] for yr, data in OTHER_CO_MULTI_EMPLOYER.items()})

    for yr, data in OTHER_CO_MULTI_EMPLOYER.items():
        total = sum(data.values())
        cur.execute(
            "INSERT INTO aggregate_contributions (company_id, year, total_amount_thousand) VALUES (?, ?, ?)",
            (2, yr, total),
        )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic_finance.db database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()