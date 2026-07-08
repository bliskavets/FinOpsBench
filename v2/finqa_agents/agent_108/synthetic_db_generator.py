import argparse
import sqlite3
import os

"""
Synthetic Database Generator
---------------------------
Creates a minimal SQLite database that captures the information required to
calculate the portion of equity-compensation securities that have already
been issued (i.e. are outstanding) for plans that have been approved by the
company’s security holders.

The database contains a single table:

    equity_compensation_plans
        id INTEGER PRIMARY KEY
        plan_category TEXT                -- e.g. "approved", "not_approved"
        outstanding_securities INTEGER    -- number of securities already issued
        remaining_securities INTEGER      -- number of securities still authorised but un-issued
        weighted_avg_exercise_price REAL  -- optional meta data (not essential for the task)

Two rows are inserted that mirror the disclosure in the original scenario.
Only the first row (category = approved) is actually needed to answer the
question but the second introduces a bit of distraction for agents.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_compensation_plans (
            id INTEGER PRIMARY KEY,
            plan_category TEXT NOT NULL,
            outstanding_securities INTEGER NOT NULL,
            remaining_securities INTEGER NOT NULL,
            weighted_avg_exercise_price REAL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic rows reflecting the disclosure."""

    data = [
        # (plan_category, outstanding, remaining, weighted_avg_price)
        ("approved", 5_171_000, 7_779_000, 25.0),
        ("not_approved", 2_014, 2_014, 0.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO equity_compensation_plans (
            plan_category, outstanding_securities, remaining_securities, weighted_avg_exercise_price
        ) VALUES (?,?,?,?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    # Remove existing db if it exists to ensure a clean build each run
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()