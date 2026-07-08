import sqlite3
import argparse

"""
synthetic_db_generator.py
------------------------
This script builds the *minimal* sqlite data-base needed to answer the question:
    "What was cash used by investing activities in 2010 in millions?"

The only information required is the amount of net cash **used** in investing
activities for 2010.  For completeness (and to make the later multi-hop tool
logic a bit more natural) we also store the 2011 and 2012 figures, even though
they are not strictly necessary at this stage.

Schema
======
Table: investing_activity
    year INTEGER PRIMARY KEY        -- fiscal year
    net_cash_used_mil REAL NOT NULL -- net cash used (in millions of dollars)

The values are taken directly from the scenario text:
    2012 : 3245
    2011 :  587
    2010 :  465  (# derived as 587 – 122 increase)

Running the script
==================
python synthetic_db_generator.py --output synthetic_finance.db
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investing_activity (
            year INTEGER PRIMARY KEY,
            net_cash_used_mil REAL NOT NULL
        );
        """
    )

    # Insert data rows
    rows = [
        (2010, 465.0),  # derived from scenario (587 – 122)
        (2011, 587.0),
        (2012, 3245.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO investing_activity (year, net_cash_used_mil) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
