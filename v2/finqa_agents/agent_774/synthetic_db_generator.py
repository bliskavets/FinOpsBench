import argparse
import sqlite3
import os

"""
This script builds a **minimal** sqlite database that is sufficient to
re-construct the net change in the Company’s unrecognised tax benefits
for fiscal year 2007.

Schema
------
1. tax_benefit_balances
   • id INTEGER PRIMARY KEY
   • date TEXT             -- ISO date of the balance
   • fiscal_year INTEGER   -- Convenience column (e.g. 2006, 2007)
   • balance INTEGER       -- In thousands of dollars

2. tax_benefit_movements  (not strictly needed for the answer but will be
   handy for later tool design and makes the path to the answer multi-hop)
   • id INTEGER PRIMARY KEY
   • fiscal_year INTEGER      -- Year in which the movement occurred
   • description TEXT         -- Narrative from the note
   • amount INTEGER           -- Signed amount, thousands of dollars
"""

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop tables if they already exist (idempotency).
    cur.execute("DROP TABLE IF EXISTS tax_benefit_balances;")
    cur.execute("DROP TABLE IF EXISTS tax_benefit_movements;")

    # ------------------------------------------------------------------
    # 1. Balances table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_benefit_balances (
            id INTEGER PRIMARY KEY,
            date TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            balance INTEGER NOT NULL
        );
        """
    )

    # Insert the two year-end balances that frame the 2007 activity.
    # All amounts are in thousands of dollars, mirroring the disclosure.
    balances = [
        ("2006-12-31", 2006, 16453),  # Beginning of period balance
        ("2007-12-29", 2007, 20409),  # Ending balance for 2007 fiscal year
    ]
    cur.executemany(
        "INSERT INTO tax_benefit_balances (date, fiscal_year, balance) VALUES (?,?,?);",
        balances,
    )

    # ------------------------------------------------------------------
    # 2. Movements table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_benefit_movements (
            id INTEGER PRIMARY KEY,
            fiscal_year INTEGER NOT NULL,
            description TEXT NOT NULL,
            amount INTEGER NOT NULL
        );
        """
    )

    movements_2007 = [
        (2007, "Gross increases related to prior period tax positions", 1279),
        (2007, "Gross decreases related to prior period tax positions", -1853),
        (2007, "Gross increases related to current period tax positions", 5340),
        (2007, "Settlements", -539),
        (2007, "Expiration of statute of limitations", -271),
    ]

    cur.executemany(
        "INSERT INTO tax_benefit_movements (fiscal_year, description, amount) VALUES (?,?,?);",
        movements_2007,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    # Ensure the directory exists.
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Build the database.
    with sqlite3.connect(args.output) as conn:
        build_db(conn)

    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()