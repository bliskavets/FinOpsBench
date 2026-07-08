import argparse
import sqlite3
from datetime import datetime

"""
This script builds a tiny sqlite database that is sufficient to answer the
question:
    "what was the percentage cumulative total shareholder return on disca for
     the five-year period ended december 31, 2013?"

Schema (kept deliberately small at this stage):
    shareholder_returns(
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        security      TEXT NOT NULL,          -- e.g. 'disca', 's&p 500'
        date          TEXT NOT NULL,          -- ISO date string: YYYY-MM-DD
        index_value   REAL NOT NULL           -- e.g. 638.56 (represents $638.56)
    )

Only the rows needed for the scenario are inserted. The dates correspond to the
six year-end points shown in the narrative: 2008-12-31 … 2013-12-31.
"""

RAW_VALUES = {
    # security : list of (date, value) tuples
    "disca": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 216.60),
        ("2010-12-31", 294.49),
        ("2011-12-31", 289.34),
        ("2012-12-31", 448.31),
        ("2013-12-31", 638.56),
    ],
    "discb": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 207.32),
        ("2010-12-31", 287.71),
        ("2011-12-31", 277.03),
        ("2012-12-31", 416.52),
        ("2013-12-31", 602.08),
    ],
    "disck": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 198.06),
        ("2010-12-31", 274.01),
        ("2011-12-31", 281.55),
        ("2012-12-31", 436.89),
        ("2013-12-31", 626.29),
    ],
    "s&p 500": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 123.45),
        ("2010-12-31", 139.23),
        ("2011-12-31", 139.23),
        ("2012-12-31", 157.90),
        ("2013-12-31", 204.63),
    ],
    "peer group": [
        ("2008-12-31", 100.00),
        ("2009-12-31", 151.63),
        ("2010-12-31", 181.00),
        ("2011-12-31", 208.91),
        ("2012-12-31", 286.74),
        ("2013-12-31", 454.87),
    ],
}

def build_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # fresh start
    cur.executescript(
        """
        DROP TABLE IF EXISTS shareholder_returns;
        CREATE TABLE shareholder_returns (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            security     TEXT NOT NULL,
            date         TEXT NOT NULL,
            index_value  REAL NOT NULL
        );
        """
    )

    # populate
    for security, rows in RAW_VALUES.items():
        for dt_str, value in rows:
            # ensure date stored as ISO string
            try:
                datetime.strptime(dt_str, "%Y-%m-%d")
            except ValueError:
                raise ValueError(f"Bad date format: {dt_str}")
            cur.execute(
                "INSERT INTO shareholder_returns (security, date, index_value) VALUES (?, ?, ?)",
                (security.lower(), dt_str, value),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite DB to create")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic DB built at {args.output}")


if __name__ == "__main__":
    main()