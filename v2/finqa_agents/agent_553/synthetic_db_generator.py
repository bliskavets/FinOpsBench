import argparse
import sqlite3

# Data extracted from the scenario (in dollars in millions)
DATA = [
    (2010, 571.1),
    (2011, 1300.4),
    (2012, 410.0),
    (2013, 195.0),
    (2014, 62.2),
]

def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the task."""
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS catastrophe_losses (
            year INTEGER PRIMARY KEY,
            pre_tax_loss REAL -- stored in absolute dollar millions value
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the hard-coded synthetic rows necessary for the question."""
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO catastrophe_losses (year, pre_tax_loss) VALUES (?, ?);",
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
