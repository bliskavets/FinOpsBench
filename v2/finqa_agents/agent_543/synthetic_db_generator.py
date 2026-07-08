import argparse
import sqlite3

# Hard-coded synthetic data mirroring the markdown table in the scenario.
# We only create the rows that are actually required to answer the question, but we
# add the other two groups from the table so that the DB looks a bit more realistic.
DATA = [
    # (group_name, year, cumulative_return)
    ("jkhy", 2011, 100.00), ("jkhy", 2012, 116.62), ("jkhy", 2013, 161.33),
    ("jkhy", 2014, 206.53), ("jkhy", 2015, 228.24), ("jkhy", 2016, 312.11),

    ("peer group", 2011, 100.00), ("peer group", 2012, 107.65), ("peer group", 2013, 126.89),
    ("peer group", 2014, 174.28), ("peer group", 2015, 219.46), ("peer group", 2016, 251.24),

    ("s&p 500", 2011, 100.00), ("s&p 500", 2012, 105.45), ("s&p 500", 2013, 127.17),
    ("s&p 500", 2014, 158.46), ("s&p 500", 2015, 170.22), ("s&p 500", 2016, 177.02),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            group_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (group_name, year)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO cumulative_returns (group_name, year, cumulative_return) VALUES (?, ?, ?);",
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()

if __name__ == "__main__":
    main()
