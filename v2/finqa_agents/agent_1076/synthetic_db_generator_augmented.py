import argparse
import sqlite3
from pathlib import Path
import random
import datetime

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate SQLite database that represents various employee
benefit plans and their related financial metrics.  The schema is intentionally
split across multiple tables and populated with both relevant and irrelevant
(records not needed to answer the target question) data to increase the
reasoning complexity for an agent.

Key design decisions for added complexity:
1. The information required to answer the question (401(k) contribution
   expense for 2006 & 2007) is now fragmented across two tables that are
   linked through a foreign-key relationship (benefit_plan  ->  plan_expense).
2. Extra metrics and plan categories are inserted to act as distractors.
3. Additional fiscal-year rows (outside the range 2006-2007) are generated for
   all plans so that the agent must filter years correctly.
4. A few dozen synthetic “noise” benefit plans are generated with random data
   so that the relevant 401(k) plan is hidden among many candidates.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Master table with one row per benefit plan
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benefit_plan (
            plan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name    TEXT    NOT NULL UNIQUE,
            category     TEXT    NOT NULL,          -- e.g. retirement, health, equity
            inception    INTEGER NOT NULL           -- year the plan started
        );
        """
    )

    # Table that stores yearly metrics associated with a benefit plan.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_expense (
            expense_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id        INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            metric         TEXT    NOT NULL,       -- e.g. contribution, administrative
            amount_millions REAL   NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES benefit_plan(plan_id)
        );
        """
    )

    # A completely unrelated table (distractor) – not needed for the answer.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_compensation (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name     TEXT NOT NULL,
            grant_year    INTEGER NOT NULL,
            expense_millions REAL NOT NULL
        );
        """
    )

    conn.commit()


def insert_core_401k_data(conn: sqlite3.Connection) -> None:
    """Insert the benefit plan that is actually needed for the question."""
    cur = conn.cursor()

    # 1. Insert the 401(k) plan definition
    cur.execute(
        """
        INSERT INTO benefit_plan (plan_name, category, inception)
        VALUES (?, ?, ?)
        """,
        ("401k salary deferral program", "retirement", 1998),
    )
    plan_id = cur.lastrowid

    # 2. Insert contribution expense for 2005-2007 (needed) plus extra noise years
    rows = [
        (plan_id, 2005, "contribution", 5.2),
        (plan_id, 2006, "contribution", 5.7),
        (plan_id, 2007, "contribution", 5.7),
        # Noise rows for additional years & metrics
        (plan_id, 2006, "administrative", 0.25),
        (plan_id, 2007, "administrative", 0.30),
        (plan_id, 2008, "contribution", 5.9),
        (plan_id, 2009, "contribution", 6.1),
    ]
    cur.executemany(
        """
        INSERT INTO plan_expense (plan_id, fiscal_year, metric, amount_millions)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()


def insert_additional_plans(conn: sqlite3.Connection, n_noise_plans: int = 25) -> None:
    """Create a series of random benefit plans to obscure the useful one."""
    cur = conn.cursor()

    plan_categories = ["retirement", "health", "equity", "wellness", "education"]

    # Simple utility to generate a plausible but fictitious plan name
    def make_plan_name(idx: int) -> str:
        prefixes = ["Supplemental", "Enhanced", "Legacy", "Regional", "Corporate"]
        suffixes = ["Benefit Plan", "Savings Program", "Healthcare Fund", "Grant Scheme"]
        return f"{random.choice(prefixes)} {random.choice(suffixes)} #{idx}"

    for i in range(n_noise_plans):
        name = make_plan_name(i + 1)
        category = random.choice(plan_categories)
        inception_year = random.randint(1985, 2015)
        cur.execute(
            """
            INSERT OR IGNORE INTO benefit_plan (plan_name, category, inception)
            VALUES (?, ?, ?)
            """,
            (name, category, inception_year),
        )
        plan_id = cur.lastrowid

        # Insert 5–10 yearly expense rows per plan, with random metrics
        years = random.sample(range(2000, 2021), k=random.randint(5, 10))
        rows = []
        metrics = ["contribution", "administrative", "premium", "service cost"]
        for yr in years:
            metric = random.choice(metrics)
            amount = round(random.uniform(1.0, 20.0), 2)
            rows.append((plan_id, yr, metric, amount))
        cur.executemany(
            """
            INSERT INTO plan_expense (plan_id, fiscal_year, metric, amount_millions)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )

    conn.commit()


def insert_equity_comp_noise(conn: sqlite3.Connection) -> None:
    """Populate the unrelated equity_compensation table with random data."""
    cur = conn.cursor()
    for yr in range(2000, 2021):
        for _ in range(3):
            plan = random.choice(
                ["RSU Plan", "Stock Option Plan", "Employee Stock Purchase Plan"]
            )
            amount = round(random.uniform(2.0, 25.0), 2)
            cur.execute(
                """
                INSERT INTO equity_compensation (plan_name, grant_year, expense_millions)
                VALUES (?, ?, ?)
                """,
                (plan, yr, amount),
            )
    conn.commit()

# --------------------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Ensure a clean slate each time the generator is run

    # Use deterministic randomness for reproducibility
    random.seed(42)

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        insert_core_401k_data(conn)
        insert_additional_plans(conn, n_noise_plans=35)  # extra noise for good measure
        insert_equity_comp_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
