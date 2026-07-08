import argparse
import sqlite3
import os


def create_database(path: str):
    """Create an SQLite database that contains the minimal information required to
    compute the percent change in the approximate risk-free interest rate
    between 2003 and 2004 (and a bit extra context for future steps).
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop tables if they already exist (idempotent generator)
    cur.execute("DROP TABLE IF EXISTS option_pricing_assumptions")

    # For extensibility we store several Black-Scholes assumptions in one table
    cur.execute(
        """
        CREATE TABLE option_pricing_assumptions (
            year INTEGER PRIMARY KEY,
            risk_free_rate REAL,          -- stored as percentage, e.g. 4.23 for 4.23%
            expected_life_years INTEGER,
            volatility_company REAL       -- percent volatility of underlying stock (company plan)
        )
        """
    )

    # Insert the synthetic data taken from the scenario
    rows = [
        (2002, 4.53, 5, 92.3),
        (2003, 4.00, 4, 86.6),
        (2004, 4.23, 4, 80.6),
    ]
    cur.executemany(
        "INSERT INTO option_pricing_assumptions (year, risk_free_rate, expected_life_years, volatility_company) VALUES (?, ?, ?, ?)",
        rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created. Defaults to synthetic_finance.db in the working directory.",
    )
    args = parser.parse_args()

    create_database(args.output)
