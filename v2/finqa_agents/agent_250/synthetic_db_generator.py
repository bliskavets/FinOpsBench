import sqlite3
import argparse

# Synthetic DB generator for the initial (simple) environment.
# It creates only the data that are strictly necessary to answer the
# question: "what is the net change in net revenue during 2008 for
# Entergy Texas, Inc.?"  
#
# Schema:
#   net_revenue(
#       year INTEGER PRIMARY KEY,
#       amount_millions REAL  -- value already expressed in millions
#   )
#
# Values inserted are taken from the scenario description:
#   2007 : 442.3
#   2008 : 440.9
#
# The net change (2008 – 2007) equals -1.4, which is what the agent will
# later need to compute via the provided tools.


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    data = [
        (2007, 442.3),
        (2008, 440.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO net_revenue(year, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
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