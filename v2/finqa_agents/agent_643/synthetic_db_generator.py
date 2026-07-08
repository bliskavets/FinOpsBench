import argparse
import sqlite3

# Data extracted from the scenario’s table (in millions)
DATA = [
    {
        "year": 2012,
        "beginning_balance": 1375,
        "inc_prior_year": 340,
        "dec_prior_year": -107,
        "inc_current_year": 467,
        "dec_settlements": -3,
        "dec_expiration": -10,
        "ending_balance": 2062,
    },
    {
        "year": 2011,
        "beginning_balance": 943,
        "inc_prior_year": 49,
        "dec_prior_year": -39,
        "inc_current_year": 425,
        "dec_settlements": 0,
        "dec_expiration": -3,
        "ending_balance": 1375,
    },
    {
        "year": 2010,
        "beginning_balance": 971,
        "inc_prior_year": 61,
        "dec_prior_year": -224,
        "inc_current_year": 240,
        "dec_settlements": -102,
        "dec_expiration": -3,
        "ending_balance": 943,
    },
]

def create_tables(conn: sqlite3.Connection):
    """Create table(s) required for the scenario."""
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS gross_unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            beginning_balance REAL,
            inc_prior_year REAL,
            dec_prior_year REAL,
            inc_current_year REAL,
            dec_settlements REAL,
            dec_expiration REAL,
            ending_balance REAL
        );
        """
    )
    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Insert the predefined rows into the database."""
    cursor = conn.cursor()
    cursor.executemany(
        """
        INSERT OR REPLACE INTO gross_unrecognized_tax_benefits (
            year, beginning_balance, inc_prior_year, dec_prior_year,
            inc_current_year, dec_settlements, dec_expiration, ending_balance
        ) VALUES (
            :year, :beginning_balance, :inc_prior_year, :dec_prior_year,
            :inc_current_year, :dec_settlements, :dec_expiration, :ending_balance
        );
        """,
        DATA,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the tax benefits scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()

if __name__ == "__main__":
    main()