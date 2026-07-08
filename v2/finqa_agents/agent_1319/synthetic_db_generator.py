import argparse
import sqlite3

"""
This script generates a *minimal* SQLite database containing the information
necessary to answer the question:
"What was the value, in billions of dollars, of operating expenses in 2000?"

Design principles for the **initial** database (not the augmented one):
1. The 2000 value itself is **NOT** stored.  
2. Instead, we store:  
   • The 2001 value of operating-expenses (2.9 B)  
   • The growth rate between 2000 and 2001 (8 %).  
   When combined, these two facts are sufficient to derive the 2000 value
   ( 2.9 / 1.08 ≈ 2.69 B ).
3. Two tables are used so that a solver must perform a two-hop reasoning path
   (get 2001 value ➜ get growth rate ➜ compute 2000 value).

Schema
------
operating_expenses
    year                 INTEGER  PRIMARY KEY
    amount_billions       REAL

expense_growth
    metric               TEXT      -- e.g. "operating_expenses"
    from_year            INTEGER   -- starting year of comparison
    to_year              INTEGER   -- ending year of comparison
    growth_percent       REAL      -- positive for increase, negative for decrease

Only the rows necessary to reproduce the answer are inserted.
"""

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS operating_expenses (
                year INTEGER PRIMARY KEY,
                amount_billions REAL
            );"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS expense_growth (
                metric TEXT,
                from_year INTEGER,
                to_year INTEGER,
                growth_percent REAL,
                PRIMARY KEY(metric, from_year, to_year)
            );"""
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert the 2001 operating expenses amount (in billions of dollars)
    cur.execute(
        "INSERT OR REPLACE INTO operating_expenses(year, amount_billions) VALUES (?, ?);",
        (2001, 2.9),
    )

    # Insert the growth rate from 2000 → 2001 for operating expenses (8 %)
    cur.execute(
        "INSERT OR REPLACE INTO expense_growth(metric, from_year, to_year, growth_percent) VALUES (?, ?, ?, ?);",
        ("operating_expenses", 2000, 2001, 8.0),
    )

    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_tables(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite DB containing minimal data to answer the operating-expenses question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
