import argparse
import sqlite3
import os

"""
synthetic_db_generator.py
------------------------
Creates a lightweight SQLite database that mimics the portion of the disclosure
table we need for the task.  Only the data required to compute the requested
percentage is inserted, but a few additional rows are provided to make the
database look realistic and to prevent the solution from being trivially
obvious.

Schema
======
financing_outstanding
    year INTEGER               -- calendar year of disclosure (e.g. 2006)
    category TEXT              -- descriptive label of the obligation
    amount_thousands INTEGER   -- amount outstanding, denominated in thousands
                                  (i.e. 1,000 represents $1,000,000)
    PRIMARY KEY (year, category)

The amounts are stored *without* the dollar sign and already scaled down to the
"in thousands" representation exactly as they appear in the note.

For purposes of the question (percentage that is current in 2006) the only two
rows strictly necessary are the rows with category = 'total' and
'current_portion'.  Nevertheless, we insert the full set of rows that appeared
in the excerpt for both 2006 and 2005 to make the DB a bit richer.
"""

def build_database(db_path: str):
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it already exists so that rerunning the script produces
        # a fresh database.
        cur.execute("DROP TABLE IF EXISTS financing_outstanding;")

        cur.execute(
            """
            CREATE TABLE financing_outstanding (
                year INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount_thousands INTEGER NOT NULL,
                PRIMARY KEY (year, category)
            );
            """
        )

        # Data for 2006 (amounts are in thousands, so 1,000 => $1,000,000)
        data_2006 = [
            (2006, "american tower credit facility", 1_000_000),
            (2006, "spectrasite credit facility", 725_000),
            (2006, "senior subordinated notes", 325_075),
            # Not issued in 2006 -> leave at zero to reflect absence
            (2006, "senior subordinated discount notes net of discount and warrant valuation", 0),
            (2006, "senior notes net of discount and premium", 728_507),
            (2006, "convertible notes net of discount", 704_596),
            (2006, "notes payable and capital leases", 59_838),
            (2006, "total", 3_543_016),
            # Current-portion row recorded positively to reflect the magnitude
            (2006, "current_portion", 253_907),
        ]

        # Data for 2005 — included to add noise / realism
        data_2005 = [
            (2005, "american tower credit facility", 793_000),
            (2005, "spectrasite credit facility", 700_000),
            (2005, "senior subordinated notes", 400_000),
            (2005, "senior subordinated discount notes net of discount and warrant valuation", 160_252),
            (2005, "senior notes net of discount and premium", 726_754),
            (2005, "convertible notes net of discount", 773_058),
            (2005, "notes payable and capital leases", 60_365),
            (2005, "total", 3_613_429),
            (2005, "current_portion", 162_153),
        ]

        cur.executemany(
            "INSERT INTO financing_outstanding (year, category, amount_thousands) VALUES (?,?,?);",
            data_2006 + data_2005,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at {args.output}.")


if __name__ == "__main__":
    main()