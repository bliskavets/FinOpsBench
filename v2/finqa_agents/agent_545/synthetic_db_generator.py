import argparse
import sqlite3

"""
Synthetic Database Generator for the inventories valuation scenario.
The resulting SQLite file contains just enough information to allow a solver
(or a Tool) to recover the FIFO and LIFO inventory balances for fiscal 2013
and, by extension, compute the percentage increase attributable to adopting
LIFO.  

Schema
------
1. inventory_balances
   - id              INTEGER PRIMARY KEY
   - year            INTEGER            -- fiscal year (e.g., 2013)
   - valuation_type  TEXT               -- 'fifo_net', 'lifo_net', 'lifo_adjustments'
   - amount          INTEGER            -- stored in raw dollars (no commas / $)

For a bit of extra realism we also store 2012 numbers, even though they are
not necessary for the answer.  This keeps the dataset small yet non-trivial.
"""

# Hard-coded values extracted from the narrative (in thousands, but we store raw)
data_rows = [
    # year, valuation_type, amount
    (2013, "fifo_net",         2424795),
    (2013, "lifo_net",         2556557),
    (2013, "lifo_adjustments",  131762),

    (2012, "fifo_net",         2182419),
    (2012, "lifo_net",         2308609),
    (2012, "lifo_adjustments",  126190),
]

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            valuation_type TEXT NOT NULL,
            amount INTEGER NOT NULL
        );
        """
    )

    # Clear any existing data (so the generator is idempotent)
    cur.execute("DELETE FROM inventory_balances;")

    # Insert rows
    cur.executemany(
        "INSERT INTO inventory_balances (year, valuation_type, amount) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for inventories valuation task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the sqlite file to create")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()