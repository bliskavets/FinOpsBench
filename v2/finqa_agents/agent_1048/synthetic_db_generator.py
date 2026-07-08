import argparse
import sqlite3

DEFAULT_DB_PATH = "synthetic_finance.db"


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed for the question.

    The question only requires us to know, for each year, two numbers:
        1. Stock-based compensation expense (before tax).
        2. The related income-tax benefit (recorded as a negative number in the
           original disclosure).

    We therefore model a single table where each row represents one fiscal
    year and stores the two figures.  A composite key (year) guarantees
    uniqueness per fiscal year.
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_compensation (
            fiscal_year INTEGER PRIMARY KEY,
            compensation_expense INTEGER NOT NULL,
            income_tax_benefit INTEGER NOT NULL
        );
        """
    )


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data required to reproduce the calculation.

    The numbers come directly from the narrative:
        • Stock-based compensation expense: 11  (USD millions)
        • Income-tax benefit:                -4 (USD millions)

    They are identical for 2015, 2016 and 2017, which will allow an agent (or
    the reference solution) to compute the effective tax rate for those years.
    """
    data = [
        (2017, 11, -4),
        (2016, 11, -4),
        (2015, 11, -4),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO stock_compensation
            (fiscal_year, compensation_expense, income_tax_benefit)
        VALUES (?, ?, ?);
        """,
        data,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the scenario.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        conn.commit()
        print(f"Synthetic database successfully created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
