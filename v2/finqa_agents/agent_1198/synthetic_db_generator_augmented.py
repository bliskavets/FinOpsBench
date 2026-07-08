import sqlite3
import argparse
import os

"""
Synthetic Database Generator – Augmented Version (Step-5)
========================================================

We create a richer schema than the minimal one produced in the first
iteration.  Extra indirection, split tables and additional (irrelevant)
rows are introduced to make the reasoning path longer and to increase
the likelihood that an agent will be distracted by non-essential data.

Schema
------
1. fiscal_year
   id INTEGER PRIMARY KEY AUTOINCREMENT
   year INTEGER UNIQUE NOT NULL

2. rent_expense_detail
   id INTEGER PRIMARY KEY AUTOINCREMENT
   fiscal_year_id INTEGER NOT NULL  -- FK ➜ fiscal_year(id)
   rent_type TEXT NOT NULL          -- e.g. "headquarters", "warehouse" …
   amount_thousand REAL NOT NULL    -- amounts kept in THOUSANDS of dollars

3. lease_totals
   id INTEGER PRIMARY KEY AUTOINCREMENT
   description TEXT NOT NULL            -- e.g. "total future minimum lease payments"
   amount_thousand REAL NOT NULL        -- amounts kept in THOUSANDS of dollars
   category TEXT                        -- e.g. "operating", "finance" (only 1 row is relevant)

All useful numbers for the task can still be derived:
– Yearly rent for 2006-2008 is obtained by summing *all* rent_expense_detail
  rows that belong to those years.  The amounts are given in thousands;  they
  must be converted to millions when aggregated (÷1000).
– The future minimum lease payments total is stored in lease_totals, also in
  thousands, again requiring a unit conversion.

Additional Noise / Decoys
-------------------------
• Extra fiscal years (2009-2012) with their own rent records are added.
• Extra rows in lease_totals (categories "finance", "capital") that are not
  needed for the answer.
"""

# ------------------------------------------------------------
# DATA CONSTANTS (truthful rows)
# ------------------------------------------------------------
# Rent expense – amounts expressed in THOUSANDS so 2.2 million → 2 200
RENT_DATA = {
    2008: {"headquarters": 1200, "warehouse": 1000},  # 1.2M + 1.0M = 2.2 M
    2007: {"headquarters": 900, "warehouse": 700},    # 0.9M + 0.7M = 1.6 M
    2006: {"headquarters": 600, "warehouse": 700},    # 0.6M + 0.7M = 1.3 M
}

#\  extra noisy years (not required)
RENT_NOISE = {
    2009: {"headquarters": 1300, "warehouse": 800},
    2010: {"headquarters": 1500, "warehouse": 900},
}

# Future minimum lease payments total (in THOUSANDS) – truth row
FUTURE_MIN_LEASE_TOTAL_K = 7754  # 7.754 M

# Additional irrelevant totals (decoys)
LEASE_TOTAL_NOISE = [
    ("total future minimum lease payments – finance leases", 5320, "finance"),
    ("total future minimum lease payments – capital leases", 2870, "capital"),
]


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_year (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rent_expense_detail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            rent_type TEXT NOT NULL,
            amount_thousand REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year (id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount_thousand REAL NOT NULL,
            category TEXT
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert fiscal years (both relevant and noisy)
    # ---------------------------------------------------------------------
    all_years = sorted(set(list(RENT_DATA.keys()) + list(RENT_NOISE.keys())))
    year_id_map = {}
    for y in all_years:
        cur.execute("INSERT INTO fiscal_year(year) VALUES(?);", (y,))
        year_id_map[y] = cur.lastrowid

    # ---------------------------------------------------------------------
    # Insert rent expense details (relevant)
    # ---------------------------------------------------------------------
    def _insert_rent(year_dict):
        for yr, components in year_dict.items():
            fid = year_id_map[yr]
            for rent_type, amt in components.items():
                cur.execute(
                    "INSERT INTO rent_expense_detail(fiscal_year_id, rent_type, amount_thousand) VALUES(?, ?, ?);",
                    (fid, rent_type, amt),
                )

    _insert_rent(RENT_DATA)
    _insert_rent(RENT_NOISE)  # noisy rows

    # ---------------------------------------------------------------------
    # Insert lease totals
    # ---------------------------------------------------------------------
    cur.execute(
        "INSERT INTO lease_totals(description, amount_thousand, category) VALUES(?, ?, ?);",
        ("total future minimum lease payments", FUTURE_MIN_LEASE_TOTAL_K, "operating"),
    )

    for desc, amt, cat in LEASE_TOTAL_NOISE:
        cur.execute(
            "INSERT INTO lease_totals(description, amount_thousand, category) VALUES(?, ?, ?);",
            (desc, amt, cat),
        )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------------
# CLI entry-point
# -------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()