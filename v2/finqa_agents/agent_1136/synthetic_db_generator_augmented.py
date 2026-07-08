import argparse
import os
import sqlite3
from pathlib import Path


"""Synthetic DB (augmented version)
This generator creates a substantially more elaborate schema than the minimal
one used in the first phase.  The information required to answer the target
question is still present, but it is now buried in a quarterly-level detail
 table among many other, potentially distracting, rows.

Schema overview
---------------
1. years
   id INTEGER  PK
   fiscal_year INTEGER UNIQUE

2. cta_quarterly  (cta = currency translation adjustment)
   id INTEGER     PK
   year_id        INTEGER  FK -> years(id)
   quarter        INTEGER     -- 1..4
   component_code TEXT        -- e.g. 'translation_adj', 'tax_effect', etc.
   amount         INTEGER     -- signed, in thousands

3. stock_repurchases  (irrelevant noise)
   id INTEGER PK
   year_id INTEGER FK -> years(id)
   quarter INTEGER
   shares_repurched REAL
   cash_spent INTEGER

The answer to the question can be obtained by:
• summing all rows in cta_quarterly that match fiscal_year = 2011 AND
  component_code = 'translation_adj'
• summing all rows that match fiscal_year = 2011 AND component_code = 'tax_effect'
Then comparing the absolute magnitudes.

This file only builds the DB; specialised tools that perform the aggregation
will be provided in tools_augmented.py in the next step.
"""


def make_dirs(file_path: str):
    Path(file_path).expanduser().parent.mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite DB to create")
    args = parser.parse_args()

    db_file = args.output
    make_dirs(db_file)

    # If DB exists, start from scratch
    if os.path.exists(db_file):
        os.remove(db_file)

    conn = sqlite3.connect(db_file)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE cta_quarterly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            quarter INTEGER CHECK (quarter BETWEEN 1 AND 4),
            component_code TEXT NOT NULL,  -- e.g. 'translation_adj', 'tax_effect', etc.
            amount INTEGER NOT NULL,        -- signed, thousands
            FOREIGN KEY(year_id) REFERENCES years(id)
        )
        """
    )

    # Completely unrelated / noisy table
    cur.execute(
        """
        CREATE TABLE stock_repurchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            quarter INTEGER CHECK (quarter BETWEEN 1 AND 4),
            shares_repurched REAL,
            cash_spent INTEGER,
            FOREIGN KEY(year_id) REFERENCES years(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Helper lambdas
    # ------------------------------------------------------------------
    def insert_year(year: int) -> int:
        cur.execute("INSERT INTO years (fiscal_year) VALUES (?)", (year,))
        return cur.lastrowid

    def insert_cta(year_id: int, quarter: int, component: str, amount: int):
        cur.execute(
            "INSERT INTO cta_quarterly (year_id, quarter, component_code, amount) VALUES (?,?,?,?)",
            (year_id, quarter, component, amount),
        )

    def insert_stock(year_id: int, quarter: int, shares: float, cash: int):
        cur.execute(
            "INSERT INTO stock_repurchases (year_id, quarter, shares_repurched, cash_spent) VALUES (?,?,?,?)",
            (year_id, quarter, shares, cash),
        )

    # ------------------------------------------------------------------
    # Populate data
    # ------------------------------------------------------------------
    # Years to include (add some irrelevant ones to increase noise)
    for yr in range(2009, 2014):
        insert_year(yr)

    # Fetch year_id mapping for convenience
    cur.execute("SELECT id, fiscal_year FROM years")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    # Manually hard-code the quarterly breakdown so that totals match the
    # numbers used in the initial simple DB.
    #   2011: translation_adj  =  5156  ( 1000 + 1200 + 1400 + 1556 )
    #         tax_effect       = -2208  ( -500 - 550 - 600 - 558 )
    data_2011 = {
        "translation_adj": [1000, 1200, 1400, 1556],
        "tax_effect":      [-500, -550, -600, -558],
        # extra noise components
        "beginning_balance": [1908, 1920, 1880, 1924],
        "ending_balance":    [2100, 2000, 1980, 2100],
    }
    for comp, amounts in data_2011.items():
        for q, amt in enumerate(amounts, start=1):
            insert_cta(year_map[2011], q, comp, amt)

    # Populate 2010 and 2009 with values that match previous simple DB totals
    # but also break them into quarters + add noise
    data_yearly = {
        2010: {
            "translation_adj": [-1200, -900, -1100, -944],  # total -4144
            "tax_effect":      [280, 300, 250, 306],        # total 1136
        },
        2009: {
            "translation_adj": [4500, 4300, 4400, 4143],    # total 17343
            "tax_effect":      [-1500, -1700, -1500, -1572],  # total -6272
        },
    }

    for yr, comps in data_yearly.items():
        for comp, amounts in comps.items():
            for q, amt in enumerate(amounts, start=1):
                insert_cta(year_map[yr], q, comp, amt)
        # Add some irrelevant components for those years as well
        for q in range(1, 5):
            insert_cta(year_map[yr], q, "misc_component", (q * yr) % 2000 - 1000)

    # Fill stock_repurchases with noise (no influence on the answer)
    import random

    for yr in range(2009, 2014):
        for q in range(1, 5):
            insert_stock(year_map[yr], q, shares=round(random.uniform(0.5, 5.0), 2), cash=random.randint(10_000, 200_000))

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
