import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a local SQLite database that contains just enough information to
answer the question:

    "At December 31, 2003 what was the percent of the total company’s federal
    net operating loss carry-forwards set to expire between 2009 to 2013?"

Schema (minimal):
    nol_carryforwards
        period        TEXT    -- human-readable label
        start_year    INTEGER -- first calendar year in the range
        end_year      INTEGER -- last calendar year in the range
        federal       INTEGER -- federal NOL amount in *thousands*
        state         INTEGER -- state  NOL amount in *thousands*

Only the rows that appear in the disclosure are inserted.  The numbers come
straight from the 10-K excerpt.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nol_carryforwards (
            period TEXT PRIMARY KEY,
            start_year INTEGER,
            end_year INTEGER,
            federal INTEGER,
            state INTEGER
        )
        """
    )

    # Data from the disclosure (all amounts already in thousands)
    data = [
        ("2004 to 2008", 2004, 2008, 1451, 483578),
        ("2009 to 2013", 2009, 2013, 12234, 66666),
        ("2014 to 2018", 2014, 2018, 10191, 235589),
        ("2019 to 2023", 2019, 2023, 903010, 728139),
        ("total",        2004, 2023, 926886, 1513972),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO nol_carryforwards (period, start_year, end_year, federal, state) "
        "VALUES (?, ?, ?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
