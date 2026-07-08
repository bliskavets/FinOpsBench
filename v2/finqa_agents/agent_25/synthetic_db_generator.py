import argparse
import sqlite3

"""
This script creates a very small synthetic SQLite database that is **just enough**
to answer the question:
    "What portion of total backlog is related to Ingalls segment?"

The information we actually need is:
  • Ingalls total backlog for the relevant year (2017 in the narrative)
  • Overall company-wide total backlog for the same year

To model that, we create a single table called `backlog` with the following
columns:
    segment TEXT      -- name of the business segment (e.g. Ingalls, Newport …)
    year    INTEGER   -- fiscal year of the backlog figure
    funded  REAL      -- funded portion (not needed for the answer, but makes the
data look realistic)
    unfunded REAL     -- unfunded portion (same as above)
    total   REAL      -- total backlog for the row (funded + unfunded)

We store one row per segment plus an additional row whose segment value is
"total" representing the company-wide backlog figures.  The specific numbers
come directly from the narrative’s table (numbers are expressed in millions):

    ┌──────────────┬───────┬────────┬──────────┬─────────┐
    │ segment      │ year  │ funded │ unfunded │ total   │
    ├──────────────┼───────┼────────┼──────────┼─────────┤
    │ Ingalls      │ 2017  │ 5920   │ 2071     │ 7991    │
    │ Newport News │ 2017  │ 6976   │ 5608     │ 12584   │
    │ Tech Sol.    │ 2017  │ 478    │ 314      │ 792     │
    │ total        │ 2017  │ 13374  │ 7993     │ 21367   │
    └──────────────┴───────┴────────┴──────────┴─────────┘

Only these rows are strictly necessary for the downstream tools to compute the
required percentage, but having the extra segments makes the database look more
realistic and forces an agent to pick the right rows instead of trivially using
a single-row table.
"""

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS backlog (
            segment   TEXT,
            year      INTEGER,
            funded    REAL,
            unfunded  REAL,
            total     REAL,
            PRIMARY KEY (segment, year)
        );
        """
    )

    # Data derived from the narrative (values are in millions)
    data_2017 = [
        ("Ingalls",        2017, 5920, 2071, 7991),
        ("Newport News",   2017, 6976, 5608, 12584),
        ("Technical Sol.", 2017, 478,  314,  792),
        ("total",          2017, 13374, 7993, 21367),
    ]

    # Insert data, ignoring if already present (idempotent)
    cur.executemany(
        """
        INSERT OR IGNORE INTO backlog (segment, year, funded, unfunded, total)
        VALUES (?, ?, ?, ?, ?);
        """,
        data_2017,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
