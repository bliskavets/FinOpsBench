import argparse
import sqlite3
import os


def create_connection(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True) if os.path.dirname(db_path) else None
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop table if it already exists to ensure idempotency
    cur.execute("DROP TABLE IF EXISTS index_values;")
    cur.execute(
        """
        CREATE TABLE index_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data required to answer the question."""
    data = [
        # Dow Jones U.S. Technology Supersector Index
        ("dow jones u.s. technology supersector index", 2011, 100),
        ("dow jones u.s. technology supersector index", 2012, 130),
        ("dow jones u.s. technology supersector index", 2013, 137),
        ("dow jones u.s. technology supersector index", 2014, 178),
        ("dow jones u.s. technology supersector index", 2015, 177),
        ("dow jones u.s. technology supersector index", 2016, 217),

        # Some additional indices (not strictly required but mimic real environment)
        ("apple inc.", 2011, 100),
        ("apple inc.", 2012, 166),
        ("apple inc.", 2013, 123),
        ("apple inc.", 2014, 183),
        ("apple inc.", 2015, 212),
        ("apple inc.", 2016, 213),

        ("s&p 500 index", 2011, 100),
        ("s&p 500 index", 2012, 130),
        ("s&p 500 index", 2013, 155),
        ("s&p 500 index", 2014, 186),
        ("s&p 500 index", 2015, 185),
        ("s&p 500 index", 2016, 213),

        ("s&p information technology index", 2011, 100),
        ("s&p information technology index", 2012, 132),
        ("s&p information technology index", 2013, 142),
        ("s&p information technology index", 2014, 183),
        ("s&p information technology index", 2015, 187),
        ("s&p information technology index", 2016, 230),
    ]

    conn.executemany(
        "INSERT INTO index_values (index_name, year, value) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Output path for the sqlite database file.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()