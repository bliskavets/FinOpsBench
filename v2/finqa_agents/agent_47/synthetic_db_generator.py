import argparse
import sqlite3
import os


def create_connection(db_file):
    # Remove existing db if it exists so that generator is idempotent
    if os.path.exists(db_file):
        os.remove(db_file)
    conn = sqlite3.connect(db_file)
    return conn


def create_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE stock_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_return REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn):
    """Insert the minimal data necessary to solve the task."""
    data = [
        # JPMorgan Chase cumulative total return values (simulated data from the scenario)
        ("jpmorgan chase", 2013, 100.00),
        ("jpmorgan chase", 2014, 109.88),
        ("jpmorgan chase", 2015, 119.07),
        ("jpmorgan chase", 2016, 160.23),
        ("jpmorgan chase", 2017, 203.07),
        ("jpmorgan chase", 2018, 189.57),

        # KBW Bank Index cumulative total return values
        ("kbw bank index", 2013, 100.00),
        ("kbw bank index", 2014, 109.36),
        ("kbw bank index", 2015, 109.90),
        ("kbw bank index", 2016, 141.23),
        ("kbw bank index", 2017, 167.49),
        ("kbw bank index", 2018, 137.82),

        # Additional rows for realism (not essential for the answer but useful for context)
        ("s&p financial index", 2013, 100.00),
        ("s&p financial index", 2014, 115.18),
        ("s&p financial index", 2015, 113.38),
        ("s&p financial index", 2016, 139.17),
        ("s&p financial index", 2017, 169.98),
        ("s&p financial index", 2018, 147.82),

        ("s&p 500 index", 2013, 100.00),
        ("s&p 500 index", 2014, 113.68),
        ("s&p 500 index", 2015, 115.24),
        ("s&p 500 index", 2016, 129.02),
        ("s&p 500 index", 2017, 157.17),
        ("s&p 500 index", 2018, 150.27),
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO stock_performance (entity, year, cumulative_return)
        VALUES (?, ?, ?)
        """,
        data,
    )
    conn.commit()


def main(output_path):
    conn = create_connection(output_path)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for stock/index performance.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    main(args.output)