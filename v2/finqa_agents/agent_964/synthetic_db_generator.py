import argparse
import sqlite3
import os

# Values taken from the scenario table.  These are the only data that are
# strictly required to compute the requested percentage.
PROPERTY_ROWS = [
    {
        "property_type": "triple-net",
        "noi": 967084,            # dollars in thousands – kept for completeness
        "number_of_properties": 573,
    },
    {
        "property_type": "seniors housing operating",
        "noi": 880026,
        "number_of_properties": 443,
    },
    {
        "property_type": "outpatient medical",
        "noi": 384068,
        "number_of_properties": 270,
    },
    # Keeping the totals row as it appears in the source document can be handy
    # for a later multi-hop plan, but is not strictly necessary to answer the
    # question.  We insert it anyway so that later tools (or traps) can rely on
    # it without having to recompute the total.
    {
        "property_type": "totals",
        "noi": 2231178,
        "number_of_properties": 1286,
    },
]

def create_db(db_path: str):
    # Remove previous copy if it exists so that reruns start cleanly.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One simple table is enough for the initial environment.
    cur.execute(
        """
        CREATE TABLE property_stats (
            property_type TEXT PRIMARY KEY,
            noi INTEGER,
            number_of_properties INTEGER
        )
        """
    )

    # Populate the table with the hard-coded values above.
    cur.executemany(
        """
        INSERT INTO property_stats (property_type, noi, number_of_properties)
        VALUES (:property_type, :noi, :number_of_properties)
        """,
        PROPERTY_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database for the Welltower scenario."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the sqlite file to create."
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
