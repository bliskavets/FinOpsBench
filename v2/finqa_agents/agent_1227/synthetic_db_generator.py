import argparse
import sqlite3

# Data extracted from the original scenario (only what is required)
UNRECOGNIZED_TAX_BENEFITS = [
    # year, ending_balance_millions
    (2015, 74.6),
    (2016, 75.9),
    (2017, 61.5),
]

EFFECTIVE_RATE_AFFECTING_AMOUNTS = [
    # year, amount_millions_that_would_have_affected_effective_rate
    (2015, 59.2),
    (2016, 57.5),
    (2017, 47.1),
]

def create_tables(cursor: sqlite3.Cursor):
    # Table holding ending balances of unrecognized tax benefits
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS UnrecognizedTaxBenefits (
            year INTEGER PRIMARY KEY,
            ending_balance_millions REAL NOT NULL
        );
        """
    )

    # Table holding amounts that would have affected the effective tax rate
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS EffectiveTaxRateRelatedAmount (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )


def populate_tables(cursor: sqlite3.Cursor):
    cursor.executemany(
        "INSERT OR REPLACE INTO UnrecognizedTaxBenefits (year, ending_balance_millions) VALUES (?, ?);",
        UNRECOGNIZED_TAX_BENEFITS,
    )

    cursor.executemany(
        "INSERT OR REPLACE INTO EffectiveTaxRateRelatedAmount (year, amount_millions) VALUES (?, ?);",
        EFFECTIVE_RATE_AFFECTING_AMOUNTS,
    )


def generate_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_tables(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the environment.")
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the SQLite database should be saved (e.g., synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
