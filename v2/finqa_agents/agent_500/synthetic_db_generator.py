import argparse
import sqlite3

"""
Synthetic Database Generator
---------------------------
Creates a minimal SQLite database that contains the data necessary to
answer the question:
    "What percentage of non-recourse debt is current as of December 31, 2010?"

Schema
======
Table: maturities
    maturity_label   TEXT PRIMARY KEY   -- e.g. '2011', '2012', 'thereafter', 'total'
    amount_millions  REAL               -- numeric value in millions of USD

Only a single table is needed at this stage because the percentage can be
computed from two rows ("2011" and "total").  The augmented version, created
later, will expand this schema.
"""

DATA = [
    ("2011", 2577.0),
    ("2012", 657.0),
    ("2013", 953.0),
    ("2014", 1839.0),
    ("2015", 1138.0),
    ("thereafter", 7957.0),
    ("total", 15121.0),
]

def create_db(path: str):
    con = sqlite3.connect(path)
    cur = con.cursor()

    # Clean up in case a stale file with the same schema already exists.
    cur.execute("DROP TABLE IF EXISTS maturities;")

    cur.execute(
        """
        CREATE TABLE maturities (
            maturity_label TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    cur.executemany(
        "INSERT INTO maturities (maturity_label, amount_millions) VALUES (?, ?);",
        DATA,
    )
    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
