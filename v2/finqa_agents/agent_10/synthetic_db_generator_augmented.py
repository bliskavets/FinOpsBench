import argparse
import os
import sqlite3
from typing import List, Tuple

"""synthetic_db_generator_augmented.py

Creates a *richer* SQLite database than the minimal version produced in
`synthetic_db_generator.py`.  The schema is deliberately normalised across
multiple related tables and seeded with numerous distractor rows so that an
agent must perform additional reasoning steps (table joins / filtering) – via
abstracted tools – to arrive at the correct answer.

The core facts that matter for the target question are:
    • General Mills Savings Plan – net assets 2007: 2303.0 (in millions USD)
    • General Mills Savings Plan – net assets 2008: 2309.9 (in millions USD)

Everything else is noise designed to increase task complexity.
"""

def _execute_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Small helper so we don’t repeat ourselves when doing executemany."""
    cur.executemany(stmt, rows)


def create_augmented_db(db_path: str) -> None:
    """Build a more complex synthetic finance database.

    Parameters
    ----------
    db_path : str
        Filesystem path where the SQLite database should be created.
    """
    # Ensure idempotency – start with a clean slate every time.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name   TEXT    NOT NULL UNIQUE,
            category    TEXT    NOT NULL  -- e.g., Defined Contribution, Defined Benefit
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_aliases (
            alias       TEXT    NOT NULL,
            plan_id     INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id),
            PRIMARY KEY (alias)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE plan_yearly_assets (
            plan_id             INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            net_assets_million  REAL    NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # Optional – purely distractor information --------------------------------
    cur.execute(
        """
        CREATE TABLE plan_yearly_contributions (
            plan_id                INTEGER NOT NULL,
            fiscal_year            INTEGER NOT NULL,
            contribution_million   REAL    NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed data – include useful rows AND plenty of irrelevant ones.
    # ------------------------------------------------------------------
    plans = [
        ("General Mills Savings Plan", "Defined Contribution"),
        ("Hourly Employee Savings Plan", "Defined Contribution"),
        ("General Mills Pension Plan", "Defined Benefit"),
        ("Supplemental Executive Retirement Plan", "Defined Benefit"),
    ]
    _execute_many(cur, "INSERT INTO plans (plan_name, category) VALUES (?, ?);", plans)

    # Capture the generated IDs so we can use them as foreign keys.
    cur.execute("SELECT plan_id, plan_name FROM plans;")
    plan_id_lookup = {name: pid for pid, name in cur.fetchall()}

    # Aliases to make look-ups (via tools) slightly trickier.
    aliases = [
        ("GM Savings Plan", plan_id_lookup["General Mills Savings Plan"]),
        ("GMSP", plan_id_lookup["General Mills Savings Plan"]),
        ("Hourly Savings", plan_id_lookup["Hourly Employee Savings Plan"]),
    ]
    _execute_many(cur, "INSERT INTO plan_aliases (alias, plan_id) VALUES (?, ?);", aliases)

    # --- Assets ---------------------------------------------------------
    assets_rows = [
        #  📌  Target rows – these two are needed to compute the answer
        (plan_id_lookup["General Mills Savings Plan"], 2007, 2303.0),
        (plan_id_lookup["General Mills Savings Plan"], 2008, 2309.9),

        #  Some additional years for flavour
        (plan_id_lookup["General Mills Savings Plan"], 2006, 2280.4),
        (plan_id_lookup["General Mills Savings Plan"], 2009, 2312.1),

        #  Distractor plans & years -------------------------------------
        (plan_id_lookup["Hourly Employee Savings Plan"], 2007, 15.2),
        (plan_id_lookup["Hourly Employee Savings Plan"], 2008, 16.0),
        (plan_id_lookup["Hourly Employee Savings Plan"], 2009, 16.5),

        (plan_id_lookup["General Mills Pension Plan"], 2007, 4100.7),
        (plan_id_lookup["General Mills Pension Plan"], 2008, 3988.3),

        (plan_id_lookup["Supplemental Executive Retirement Plan"], 2008, 112.2),
    ]
    _execute_many(
        cur,
        "INSERT INTO plan_yearly_assets (plan_id, fiscal_year, net_assets_million) VALUES (?, ?, ?);",
        assets_rows,
    )

    # --- Contributions (purely noise) ----------------------------------
    contribution_rows = [
        (plan_id_lookup["General Mills Savings Plan"], 2007, 140.0),
        (plan_id_lookup["General Mills Savings Plan"], 2008, 145.5),
        (plan_id_lookup["General Mills Pension Plan"], 2008, 275.0),
    ]
    _execute_many(
        cur,
        "INSERT INTO plan_yearly_contributions (plan_id, fiscal_year, contribution_million) VALUES (?, ?, ?);",
        contribution_rows,
    )

    # Finalise -----------------------------------------------------------
    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------
# CLI entry-point so the harness can call `python synthetic_db_generator_augmented.py`.
# ----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic SQLite finance database.")
    parser.add_argument(
        "--output", "--db_path", dest="db_path", default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.")
    args = parser.parse_args()

    create_augmented_db(args.db_path)
    print(f"Augmented synthetic database created at: {args.db_path}")
