import argparse
import sqlite3
from pathlib import Path

"""
This script generates a synthetic SQLite database containing the minimal
information necessary to answer the question:

    "For the fourth quarter of 2016 what was the total number of shares
    purchased in December?"

The database includes a single table `share_repurchases_q4_2016` with the data
from the table embedded in the scenario description.  Only the columns needed
for the computation are included, but additional columns mirroring the source
material are added for realism and to enable future extensions.
"""


DATA = [
    # period,                      shares_purchased, avg_price, shares_prog, max_remaining
    ("oct. 1 through oct. 31",       3_501_308,        92.89,     3_452_500,   23_769_426),
    ("nov. 1 through nov. 30",       2_901_167,        95.68,     2_876_067,   20_893_359),
    ("dec. 1 through dec. 31",       3_296_652,       104.30,     3_296_100,   17_597_259),
    ("total",                        9_699_127,        97.60,     9_624_667,           None),
]


def create_db(path: Path):
    if path.exists():
        path.unlink()  # ensure fresh DB each time
    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE share_repurchases_q4_2016 (
                period TEXT PRIMARY KEY,
                shares_purchased INTEGER NOT NULL,
                average_price REAL,
                shares_purchased_program INTEGER,
                max_remaining INTEGER
            );
            """
        )
        cur.executemany(
            """
            INSERT INTO share_repurchases_q4_2016 (
                period,
                shares_purchased,
                average_price,
                shares_purchased_program,
                max_remaining
            ) VALUES (?, ?, ?, ?, ?);
            """,
            DATA,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    create_db(output_path)


if __name__ == "__main__":
    main()
