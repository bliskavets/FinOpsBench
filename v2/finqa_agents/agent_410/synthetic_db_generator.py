import argparse
import sqlite3

"""
This script generates a minimal synthetic finance database that contains the
information necessary to calculate the percentage of Property & Casualty
contractual obligations that are due in less than one year.

It creates a single table `contractual_obligations` with the following schema:
    category               TEXT PRIMARY KEY
    total                  REAL  -- aggregate amount of obligations (same units)
    less_than_1_year       REAL  -- amount due in < 1 year
    one_to_three_years     REAL
    three_to_five_years    REAL
    more_than_five_years   REAL

For realism, a handful of additional categories (life, long-term debt, etc.)
are also inserted, but only the Property & Casualty row is required to answer
our specific question.
"""

def create_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create the table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            category TEXT PRIMARY KEY,
            total REAL,
            less_than_1_year REAL,
            one_to_three_years REAL,
            three_to_five_years REAL,
            more_than_five_years REAL
        );
        """
    )

    # Insert synthetic data matching the scenario (values in millions)
    data = [
        (
            "Property & Casualty",
            21885,
            5777,
            6150,
            3016,
            6942,
        ),
        (
            "Life, Annuity & Disability",
            281998,
            18037,
            37318,
            40255,
            186388,
        ),
        (
            "Long-Term Debt",
            9093,
            536,
            1288,
            1613,
            5656,
        ),
        (
            "Operating Lease",
            723,
            175,
            285,
            162,
            101,
        ),
        (
            "Purchase Obligations",
            1764,
            1614,
            120,
            14,
            16,
        ),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO contractual_obligations (
            category, total, less_than_1_year, one_to_three_years,
            three_to_five_years, more_than_five_years
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the sqlite database",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
