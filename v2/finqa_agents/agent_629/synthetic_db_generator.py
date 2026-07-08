import argparse
import sqlite3
from pathlib import Path


def create_schema(connection: sqlite3.Connection):
    """Create the minimal schema needed for the task.

    We store cumulative shareholder return values (assuming an initial $100
    investment) for different companies / indices by fiscal year.
    """
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            company TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            PRIMARY KEY (company, fiscal_year)
        );
        """
    )
    connection.commit()


def populate_data(connection: sqlite3.Connection):
    """Insert synthetic data that is sufficient to answer the question.

    The question is: "What was the percentage cumulative total shareholder
    return for the four years ended 2014?"  
    To compute this we need Apple Inc.'s cumulative value in 2010 (the base
    year, $100) and in 2014 ($254).  
    We also insert the remaining years and the benchmark indices so that the
    database looks realistic, though they are not strictly needed to obtain
    the answer.
    """

    apple_data = {
        2010: 100,
        2011: 138,
        2012: 229,
        2013: 170,
        2014: 254,
        2015: 294,
    }

    sp500_data = {
        2010: 100,
        2011: 101,
        2012: 132,
        2013: 157,
        2014: 188,
        2015: 187,
    }

    sp_it_data = {
        2010: 100,
        2011: 104,
        2012: 137,
        2013: 147,
        2014: 190,
        2015: 194,
    }

    dj_tech_data = {
        2010: 100,
        2011: 103,
        2012: 134,
        2013: 141,
        2014: 183,
        2015: 183,
    }

    cursor = connection.cursor()

    def insert_series(company_name: str, series: dict):
        cursor.executemany(
            "INSERT OR REPLACE INTO cumulative_returns (company, fiscal_year, cumulative_value) VALUES (?, ?, ?);",
            [(company_name, yr, val) for yr, val in series.items()],
        )

    insert_series("Apple Inc.", apple_data)
    insert_series("S&P 500 Index", sp500_data)
    insert_series("S&P Information Technology Index", sp_it_data)
    insert_series("Dow Jones U.S. Technology Supersector Index", dj_tech_data)

    connection.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite database for shareholder return scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )

    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create (or overwrite) the database
    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
