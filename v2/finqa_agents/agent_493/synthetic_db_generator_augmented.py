import argparse
import os
import sqlite3
from random import uniform, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an augmented SQLite database that keeps the numbers needed for the
question but hides them inside a more realistic multi-table financial data
model.  Irrelevant rows and columns are added so an agent must pick the right
join path and aggregate correctly.

Schema (simplified ER-style):

1. fiscal_years
   - fy_id              INTEGER PRIMARY KEY
   - year               INTEGER UNIQUE
   - reporting_currency TEXT

2. liquidity_accounts   (breaks down cash & equivalents into components)
   - acct_id            INTEGER PRIMARY KEY
   - fy_id              INTEGER  REFERENCES fiscal_years(fy_id)
   - acct_type          TEXT     -- e.g. "cash", "cash_equiv", "marketable_sec"
   - amount_mn          REAL     -- amounts in millions USD

3. income_statement_items
   - item_id            INTEGER PRIMARY KEY
   - fy_id              INTEGER  REFERENCES fiscal_years(fy_id)
   - category           TEXT     -- e.g. "revenue", "expense", "other_income"
   - subcategory        TEXT     -- e.g. "interest_income"
   - amount_mn          REAL

4. interest_rate_sensitivity  (noise / trap table)
   - sens_id            INTEGER PRIMARY KEY
   - fy_id              INTEGER
   - scenario           TEXT   -- "plus_100bp", "minus_100bp", etc.
   - delta_interest_exp REAL

Only a subset of the rows are actually required to answer the target question
(cash & equivalents components for 2016 and interest income for 2015).  The
rest is filler.
"""

# Use a deterministic random seed for reproducibility of the noisy rows
seed(42)

def create_database(db_path: str):
    # Clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            fy_id INTEGER PRIMARY KEY,
            year  INTEGER UNIQUE,
            reporting_currency TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE liquidity_accounts (
            acct_id   INTEGER PRIMARY KEY,
            fy_id     INTEGER NOT NULL,
            acct_type TEXT NOT NULL,
            amount_mn REAL NOT NULL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE income_statement_items (
            item_id     INTEGER PRIMARY KEY,
            fy_id       INTEGER NOT NULL,
            category    TEXT NOT NULL,
            subcategory TEXT NOT NULL,
            amount_mn   REAL NOT NULL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_rate_sensitivity (
            sens_id INTEGER PRIMARY KEY,
            fy_id   INTEGER NOT NULL,
            scenario TEXT NOT NULL,
            delta_interest_exp REAL NOT NULL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert core fiscal years
    # ------------------------------------------------------------------
    fiscal_year_rows = [
        (1, 2014, "USD"),
        (2, 2015, "USD"),
        (3, 2016, "USD"),
        (4, 2017, "USD"),  # extra year – noise
    ]
    cur.executemany("INSERT INTO fiscal_years VALUES (?, ?, ?)", fiscal_year_rows)

    # ------------------------------------------------------------------
    # Insert liquidity breakdown
    # For 2016 (fy_id=3) we need amounts that add up to 1,100.6
    # We'll split it into three parts.  Slight rounding variations make
    # an agent sum them rather than picking one field.
    #
    liquidity_rows = [
        # FY 2016 (needed for answer)
        (1, 3, "cash",                 400.2),
        (2, 3, "cash_equiv",           350.2),
        (3, 3, "marketable_sec",       350.2),

        # Irrelevant years – noise
        (4, 2, "cash",                 300.0),
        (5, 2, "cash_equiv",           200.0),
        (6, 2, "marketable_sec",       450.0),
        (7, 1, "cash",                 250.0),
        (8, 4, "cash",                 500.0),
        (9, 4, "cash_equiv",           400.0),
    ]
    cur.executemany(
        "INSERT INTO liquidity_accounts VALUES (?, ?, ?, ?)", liquidity_rows
    )

    # ------------------------------------------------------------------
    # Insert income statement items (interest income + a lot of filler)
    # ------------------------------------------------------------------
    income_rows = [
        # Interest income values (needed)
        (1, 2, "other_income", "interest_income", 22.8),  # 2015
        (2, 3, "other_income", "interest_income", 20.1),  # 2016
        # Filler categories
        (3, 2, "revenue", "product", 1500.0),
        (4, 3, "revenue", "product", 1600.0),
        (5, 2, "expense", "operating", 900.0),
        (6, 3, "expense", "operating", 950.0),
        (7, 4, "other_income", "interest_income", 18.0),  # noise year
    ]
    cur.executemany(
        "INSERT INTO income_statement_items VALUES (?, ?, ?, ?, ?)", income_rows
    )

    # ------------------------------------------------------------------
    # Insert some random rows into interest_rate_sensitivity – pure noise
    # ------------------------------------------------------------------
    sensitivity_rows = []
    row_id = 1
    for fy_id in (1, 2, 3, 4):
        for scenario in ("plus_100bp", "minus_100bp"):
            # Random unreal delta numbers just for distraction
            delta = round(uniform(-50.0, 50.0), 2)
            sensitivity_rows.append((row_id, fy_id, scenario, delta))
            row_id += 1
    cur.executemany(
        "INSERT INTO interest_rate_sensitivity VALUES (?, ?, ?, ?)",
        sensitivity_rows,
    )

    # Finalize
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
