import argparse
import sqlite3

# Synthetic database generator for the financial scenario
# This generator creates the minimal schema and data required to answer the question:
# "what is the variation observed in the percentual decrease of the large market same-store
#  and the secondary market same-store during 2014 and 2015?"
#
# We only need the revenue (or expense) figures for 2014 and 2015 for the two segments so
# that the percentage change and the variation between those percentages can be
# calculated later by the tools / correct_plan.

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Table that stores yearly amounts for each segment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (segment, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Data derived from the table in the scenario description (amounts in thousands USD)
    data = [
        ("large market same store", 2014, 174_957),
        ("large market same store", 2015, 168_872),
        ("secondary market same store", 2014, 86_058),
        ("secondary market same store", 2015, 85_008),
        # We purposefully do NOT include other segments here – they are unnecessary
        # for the basic scenario; they will be added in the augmented generator.
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO segment_financials (segment, year, amount)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created",
    )
    args = parser.parse_args()
    main(args.output)
