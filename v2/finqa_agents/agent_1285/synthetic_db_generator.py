import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create the synthetic finance database and populate it with the cumulative
    total shareholder return data that are required to answer the question.

    We keep the schema intentionally minimal – just what is needed for the
    subsequent tools – but realistic enough (security, date, value columns).
    """
    # Delete the DB file if it already exists to create a fresh database
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Basic schema: one table with security, date and value
    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            security TEXT NOT NULL,
            report_date TEXT NOT NULL,
            value REAL NOT NULL
        );
        """
    )

    # Raw data taken from the scenario's table
    raw_rows = [
        # security, date, value
        ("disca", "2008-12-31", 102.53),
        ("disca", "2009-12-31", 222.09),
        ("disca", "2010-12-31", 301.96),
        ("disca", "2011-12-31", 296.67),
        ("disca", "2012-12-31", 459.67),

        ("discb", "2008-12-31", 78.53),
        ("discb", "2009-12-31", 162.82),
        ("discb", "2010-12-31", 225.95),
        ("discb", "2011-12-31", 217.56),
        ("discb", "2012-12-31", 327.11),

        ("disck", "2008-12-31", 83.69),
        ("disck", "2009-12-31", 165.75),
        ("disck", "2010-12-31", 229.31),
        ("disck", "2011-12-31", 235.63),
        ("disck", "2012-12-31", 365.63),

        ("s&p 500", "2008-12-31", 74.86),
        ("s&p 500", "2009-12-31", 92.42),
        ("s&p 500", "2010-12-31", 104.24),
        ("s&p 500", "2011-12-31", 104.23),
        ("s&p 500", "2012-12-31", 118.21),

        ("peer group", "2008-12-31", 68.79),
        ("peer group", "2009-12-31", 100.70),
        ("peer group", "2010-12-31", 121.35),
        ("peer group", "2011-12-31", 138.19),
        ("peer group", "2012-12-31", 190.58),
    ]

    cur.executemany(
        "INSERT INTO cumulative_returns (security, report_date, value) VALUES (?, ?, ?);",
        raw_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic finance database successfully created at {args.output}")


if __name__ == "__main__":
    main()
