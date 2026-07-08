import argparse
import sqlite3


def create_financials_table(conn: sqlite3.Connection):
    """Create the financials table if it does not already exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financials (
            metric_name TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (metric_name, year)
        );
        """
    )
    conn.commit()


def populate_financials(conn: sqlite3.Connection):
    """Populate the financials table with the minimum data required for the task."""
    # Data derived from the scenario description table
    data = [
        ("net_interest_revenue", 2010, 13831.0),
        ("total_revenues_net_interest_expense", 2010, 15826.0),
        # A handful of extra rows (not strictly needed for the answer, but realistic)
        ("net_interest_revenue", 2009, 12995.0),
        ("net_interest_revenue", 2008, 17136.0),
        ("total_revenues_net_interest_expense", 2009, 17765.0),
        ("total_revenues_net_interest_expense", 2008, 23498.0),
    ]

    conn.executemany(
        """
        INSERT OR REPLACE INTO financials (metric_name, year, value)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite DB for the finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    # Ensure foreign keys & other pragmas if desired
    conn.execute("PRAGMA foreign_keys = ON;")

    create_financials_table(conn)
    populate_financials(conn)

    conn.close()


if __name__ == "__main__":
    main()
