import argparse
import sqlite3
from datetime import date


def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create tables needed for the synthetic financial scenario."""
    cursor = conn.cursor()

    # A very simple schema that stores yearly cumulative total-return values for each entity
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            report_date TEXT NOT NULL,  -- ISO date string: YYYY-MM-DD
            cumulative_value REAL NOT NULL  -- Value of $100 invested on 2008-09-30 (dividends reinvested)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Populate the table with the six yearly data points contained in the scenario."""

    # Data copied from the narrative (these are the only figures needed to answer the question)
    dates = [
        "2008-09-30",
        "2009-09-30",
        "2010-09-30",
        "2011-09-30",
        "2012-09-30",
        "2013-09-30",
    ]

    values = {
        "apple inc.": [100, 163, 250, 335, 589, 431],
        "s&p 500 index": [100, 93, 103, 104, 135, 161],
        "s&p computer hardware index": [100, 118, 140, 159, 255, 197],
        "dow jones us technology supersector index": [100, 111, 124, 128, 166, 175],
    }

    cursor = conn.cursor()

    # Insert rows for every entity / date combination
    for entity, yearly_values in values.items():
        for d, val in zip(dates, yearly_values):
            cursor.execute(
                "INSERT INTO stock_performance (entity, report_date, cumulative_value) VALUES (?, ?, ?)",
                (entity, d, val),
            )

    conn.commit()


def main(output_path: str):
    conn = create_connection(output_path)
    create_tables(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic financial database for the Apple vs. S&P scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    main(args.output)