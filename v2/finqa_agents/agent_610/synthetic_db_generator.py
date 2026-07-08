import argparse
import sqlite3


def create_base_tables(conn: sqlite3.Connection):
    """Create the minimal set of tables needed for the task."""
    cur = conn.cursor()
    # Table to hold cumulative total return values for each entity and year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            year INTEGER NOT NULL,
            return_value REAL NOT NULL,
            UNIQUE(entity, year)
        );
        """
    )
    conn.commit()


def populate_base_data(conn: sqlite3.Connection):
    """Populate the table with the exact values taken from the scenario."""
    # Data derived from the scenario description
    data = [
        # JPMorgan Chase
        ("jpmorgan chase", 2012, 100.00),
        ("jpmorgan chase", 2013, 136.71),
        ("jpmorgan chase", 2014, 150.22),
        ("jpmorgan chase", 2015, 162.79),
        ("jpmorgan chase", 2016, 219.06),
        ("jpmorgan chase", 2017, 277.62),
        # S&P 500 Index
        ("s&p 500 index", 2012, 100.00),
        ("s&p 500 index", 2013, 132.37),
        ("s&p 500 index", 2014, 150.48),
        ("s&p 500 index", 2015, 152.55),
        ("s&p 500 index", 2016, 170.78),
        ("s&p 500 index", 2017, 208.05),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT OR IGNORE INTO cumulative_returns (entity, year, return_value)
           VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be stored",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_base_tables(conn)
    populate_base_data(conn)

    conn.close()


if __name__ == "__main__":
    main()