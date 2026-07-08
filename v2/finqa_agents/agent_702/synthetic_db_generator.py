import argparse
import sqlite3
import os

"""
Synthetic Database Generator (simple version)
--------------------------------------------
This script creates a minimal SQLite database that contains exactly the
information required to compute the 2015 unfavorable foreign-currency
impact in operating expenses.

Schema
======
1. revenues_fx_impact
   - year INTEGER PRIMARY KEY
   - impact_million INTEGER  -- Unfavourable FX impact on revenues (in USD millions)

2. net_earnings_fx_impact
   - year INTEGER PRIMARY KEY
   - impact_million INTEGER  -- Unfavourable FX impact on net earnings (in USD millions)

Only 2016 and 2015 are needed, but we also add a dummy row for 2014 to show
that the database could contain extra, irrelevant data.
"""

def create_tables(con):
    cur = con.cursor()

    cur.execute(
        """CREATE TABLE IF NOT EXISTS revenues_fx_impact (
                year INTEGER PRIMARY KEY,
                impact_million INTEGER NOT NULL
            );"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS net_earnings_fx_impact (
                year INTEGER PRIMARY KEY,
                impact_million INTEGER NOT NULL
            );"""
    )

    con.commit()


def populate_data(con):
    cur = con.cursor()

    # Data points extracted from the scenario description
    revenue_data = [
        (2016, 100),  # $100 million unfavourable FX impact on revenues in 2016
        (2015, 243),  # $243 million unfavourable FX impact on revenues in 2015
        (2014, 0),    # placeholder / irrelevant row
    ]

    net_data = [
        (2016, 10),   # $10 million unfavourable FX impact on net earnings in 2016
        (2015, 31),   # $31 million unfavourable FX impact on net earnings in 2015
        (2014, 0),    # placeholder / irrelevant row
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO revenues_fx_impact (year, impact_million) VALUES (?, ?);",
        revenue_data,
    )

    cur.executemany(
        "INSERT OR REPLACE INTO net_earnings_fx_impact (year, impact_million) VALUES (?, ?);",
        net_data,
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )

    args = parser.parse_args()

    # remove the file if it already exists to ensure a clean state
    if os.path.exists(args.output):
        os.remove(args.output)

    con = sqlite3.connect(args.output)

    try:
        create_tables(con)
        populate_data(con)
    finally:
        con.close()

    print(f"Synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
