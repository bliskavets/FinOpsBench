import argparse
import sqlite3
import os

"""
This script creates a *minimal* synthetic SQLite database that is sufficient to
answer the sample question:

    "What portion of the securities approved by the security holders remains
     available for future issuance?"

Schema (non-augmented version)
==============================
1. plan_categories
   • id   INTEGER  PRIMARY KEY
   • category TEXT                -- human-readable description
   • approved_by_security_holders INTEGER  -- 1 if yes, 0 otherwise

2. equity_plan_stats
   • plan_id                       INTEGER  -- FK -> plan_categories.id
   • number_issued                 INTEGER  -- column (a)
   • weighted_avg_exercise_price   REAL     -- $ value, not used yet
   • number_remaining              INTEGER  -- column (c)

Only the rows that are required to answer the question are inserted.  This
simple, normalized split will already force an agent to perform at least two
look-ups (find the relevant plan and then fetch its stats), enabling multi-hop
reasoning in later steps when tools are constructed on top of it.
"""

def create_db(path: str):
    # Remove existing file to allow re-generation
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. plan_categories
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_categories (
            id INTEGER PRIMARY KEY,
            category TEXT NOT NULL,
            approved_by_security_holders INTEGER NOT NULL CHECK (approved_by_security_holders IN (0,1))
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2. equity_plan_stats (one-to-one with plan_categories for now)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE equity_plan_stats (
            plan_id INTEGER NOT NULL,
            number_issued INTEGER NOT NULL,
            weighted_avg_exercise_price REAL NOT NULL,
            number_remaining INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plan_categories(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate with the single relevant plan
    # ---------------------------------------------------------------------
    # Insert into plan_categories
    cur.execute(
        """INSERT INTO plan_categories (id, category, approved_by_security_holders)
               VALUES (?, ?, ?);""",
        (1, "equity compensation plans approved by security holders", 1),
    )

    # Insert matching stats (the numbers come from the scenario/table)
    cur.execute(
        """INSERT INTO equity_plan_stats (plan_id, number_issued, weighted_avg_exercise_price, number_remaining)
               VALUES (?, ?, ?, ?);""",
        (1, 1_471_449, 136.62, 3_578_241),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
