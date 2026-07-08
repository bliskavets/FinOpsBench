import argparse
import sqlite3

"""
This script builds a very small synthetic SQLite database that contains exactly the
information necessary (and just a little bit of distracting extra data) to answer
our question:
    "In 2018, what percentage of stock-based compensation consisted of stock options?"

Schema (only what is really required):
-----------------------------------------------------------------------
stock_compensation (
    year      INTEGER NOT NULL,
    category  TEXT    NOT NULL,   -- e.g. "stock_options", "rsus", "espp"
    amount    REAL    NOT NULL,   -- dollar value in millions (or any unit)
    PRIMARY KEY (year, category)
)

We insert three compensation categories for each of three years (2016-2018).
The 2018 data are chosen so that:
      stock_options / total_compensation = 9 / 50 = 0.18  →  18 %

Rows for 2016-2017 are added only to create noise.
"""

def build_database(db_path: str):
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # (Re)create the single table we need.
    cur.execute("DROP TABLE IF EXISTS stock_compensation")
    cur.execute(
        """
        CREATE TABLE stock_compensation (
            year      INTEGER NOT NULL,
            category  TEXT    NOT NULL,
            amount    REAL    NOT NULL,
            PRIMARY KEY (year, category)
        )
        """
    )

    # Helper for inserts
    def add(year, category, amount):
        cur.execute(
            "INSERT INTO stock_compensation (year, category, amount) VALUES (?, ?, ?)",
            (year, category, amount),
        )

    # 2018 – the only year relevant for the answer --------------------------------
    add(2018, "stock_options", 9)
    add(2018, "rsus",          35)
    add(2018, "espp",           6)

    # 2017 – extra / distracting data --------------------------------------------
    add(2017, "stock_options", 8)
    add(2017, "rsus",          32)
    add(2017, "espp",           5)

    # 2016 – more distracting data ------------------------------------------------
    add(2016, "stock_options", 7)
    add(2016, "rsus",          30)
    add(2016, "espp",           5)

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path where the SQLite DB will be written")
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()