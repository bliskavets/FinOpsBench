import argparse
import sqlite3

"""
This script builds a minimal SQLite database that contains the information
needed to answer the question:
    "For the years ended December 31, 2017, 2016, and 2015, what was the
     average beginning balance in millions?"

Database design (kept intentionally simple for step-2):
------------------------------------------------------
Table: valuation_allowance_rollforward
    id               INTEGER PRIMARY KEY AUTOINCREMENT
    fiscal_year      INTEGER             -- e.g. 2017
    category         TEXT                -- e.g. "beginning_balance", "expense", "ending_balance"
    amount_thousands INTEGER             -- value taken from the scenario table, in *thousands*

Only three rows (category = "beginning_balance") are strictly necessary to
answer the question, but we also add the expense and ending balance rows to
make the table look realistic.
"""

def build_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS valuation_allowance_rollforward (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year      INTEGER,
            category         TEXT,
            amount_thousands INTEGER
        )
        """
    )

    # Clear any existing data (re-runnable script)
    cur.execute("DELETE FROM valuation_allowance_rollforward")

    # Insert data for the three years (values extracted from the scenario)
    data_rows = [
        # Beginning balance rows (the ones needed to compute the answer)
        (2017, "beginning_balance", 96838),
        (2016, "beginning_balance", 98966),
        (2015, "beginning_balance", 85207),

        # Additional rows for realism / potential traps
        (2017, "expense", 30445),
        (2016, "expense", -2128),
        (2015, "expense", 13759),

        (2017, "ending_balance", 127283),
        (2016, "ending_balance", 96838),
        (2015, "ending_balance", 98966),
    ]

    cur.executemany(
        "INSERT INTO valuation_allowance_rollforward (fiscal_year, category, amount_thousands) VALUES (?, ?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for valuation allowance rollforward example.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite database will be created.")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()