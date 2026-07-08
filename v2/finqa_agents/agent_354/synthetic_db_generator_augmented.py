import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
This augmented DB generator creates a significantly more elaborate schema than the
minimal one used previously.  We split the original retirement_contributions
information across several relational tables and add a variety of unrelated data
intended to distract a naïve agent.

Schema overview (only a subset is needed for the real answer):

1. plans
   id INTEGER  PRIMARY KEY
   plan_name  TEXT          -- e.g., "401(k) Savings Plan"
   sponsor    TEXT          -- e.g., company name (irrelevant)

2. contribution_entries  (the ONLY table ultimately required to compute answer)
   id               INTEGER PRIMARY KEY
   plan_id          INTEGER  REFERENCES plans(id)
   contribution_year INTEGER  -- calendar year
   contribution_type TEXT     -- "company_match", "employee", "profit_share", etc.
   amount_cents      INTEGER  -- store as integer cents to mimic real-world practice

3. employees  (completely irrelevant to the task)
   id INTEGER PRIMARY KEY
   first_name TEXT
   last_name  TEXT
   hire_date  TEXT  -- ISO date
   termination_date TEXT

4. salaries  (irrelevant)
   id INTEGER PRIMARY KEY
   employee_id INTEGER REFERENCES employees(id)
   year INTEGER
   salary_cents INTEGER

5. financial_notes  (irrelevant narrative data)
   id INTEGER PRIMARY KEY
   note_year INTEGER
   note_text TEXT

Only contribution_entries with contribution_type == "company_match" for plan_id = 1
and years 2000-2002 are useful for the correct answer. All other rows, tables and
fields serve to increase search space complexity.
"""

# --------------------------------------------------------------------------------------
# Data definitions that will be inserted
# --------------------------------------------------------------------------------------

COMPANY_MATCH_DOLLAR_AMOUNTS = {
    2000: 1_593_000,
    2001: 1_540_000,
    2002:   979_000,
}

# Additional dummy years & contribution types to distract an agent
ADDITIONAL_YEARS = [1998, 1999, 2003, 2004, 2005]
CONTRIBUTION_TYPES = ["company_match", "employee", "profit_share", "catch_up"]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY,
            plan_name TEXT NOT NULL,
            sponsor TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contribution_entries (
            id INTEGER PRIMARY KEY,
            plan_id INTEGER NOT NULL,
            contribution_year INTEGER NOT NULL,
            contribution_type TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(id)
        );
        """
    )

    # Irrelevant tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            hire_date TEXT,
            termination_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS salaries (
            id INTEGER PRIMARY KEY,
            employee_id INTEGER,
            year INTEGER,
            salary_cents INTEGER,
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_notes (
            id INTEGER PRIMARY KEY,
            note_year INTEGER,
            note_text TEXT
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the real 401(k) company match data required for the answer."""
    cur = conn.cursor()

    # Insert one plan record representing the 401(k) plan
    cur.execute(
        "INSERT INTO plans(id, plan_name, sponsor) VALUES(1, ?, ?)",
        ("401(k) Savings Plan", "American Tower Corporation"),
    )

    # Insert company match entries (convert dollars to cents)
    for yr, dollars in COMPANY_MATCH_DOLLAR_AMOUNTS.items():
        cents = dollars * 100
        cur.execute(
            """
            INSERT INTO contribution_entries(plan_id, contribution_year, contribution_type, amount_cents)
            VALUES (1, ?, 'company_match', ?)
            """,
            (yr, cents),
        )

    conn.commit()


def populate_distractor_data(conn: sqlite3.Connection):
    """Populate the remaining tables with data that is *not* needed to answer the task."""
    cur = conn.cursor()

    # Random employees (irrelevant)
    first_names = ["Alex", "Sam", "Jamie", "Dana", "Pat", "Taylor"]
    last_names = ["Smith", "Johnson", "Lee", "Brown", "Garcia", "Martinez"]

    for emp_id in range(1, 51):  # 50 dummy employees
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        hire_year = random.randint(1995, 2004)
        hire_date = f"{hire_year}-01-15"
        termination_date = None if random.random() < 0.8 else f"{hire_year + random.randint(1,5)}-12-31"
        cur.execute(
            "INSERT INTO employees(id, first_name, last_name, hire_date, termination_date) VALUES(?,?,?,?,?)",
            (emp_id, fn, ln, hire_date, termination_date),
        )

    # Salaries (irrelevant)
    for emp_id in range(1, 51):
        for yr in range(1998, 2006):
            salary_cents = random.randint(40_000, 150_000) * 100
            cur.execute(
                "INSERT INTO salaries(employee_id, year, salary_cents) VALUES(?,?,?)",
                (emp_id, yr, salary_cents),
            )

    # Additional contribution entries (mixing different types and years)
    for yr in ADDITIONAL_YEARS:
        for ctype in CONTRIBUTION_TYPES:
            # Skip duplicates for company_match on 2000-2002 that we inserted already
            if ctype == "company_match" and yr in COMPANY_MATCH_DOLLAR_AMOUNTS:
                continue
            amount_cents = random.randint(100_000, 2_000_000) * 100
            cur.execute(
                "INSERT INTO contribution_entries(plan_id, contribution_year, contribution_type, amount_cents) "
                "VALUES (1, ?, ?, ?)",
                (yr, ctype, amount_cents),
            )

    # Financial notes (irrelevant narrative)
    sample_paragraph = (
        "The Company adheres to conservative investment principles ensuring plan assets are diversified across "
        "multiple fund families.  Management periodically reviews contribution levels relative to peer benchmarks." 
    )
    for yr in range(1998, 2006):
        cur.execute(
            "INSERT INTO financial_notes(note_year, note_text) VALUES(?, ?)",
            (yr, sample_paragraph),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with distracting schema")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    # Guarantee deterministic pseudo-random data for repeatability
    random.seed(42)

    # Remove existing DB to avoid stale data
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_distractor_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database generated at {args.output} – {datetime.now().isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
