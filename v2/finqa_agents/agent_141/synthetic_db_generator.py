import argparse
import sqlite3
import os

# Data mirroring the scenario's consolidated portfolio table
PORTFOLIO_DATA = [
    {
        "property_type": "triple-net",
        "net_operating_income": 1_208_860,  # dollars in thousands
        "percentage_noi": 50.3,            # percent
        "num_properties": 631,
    },
    {
        "property_type": "seniors housing operating",
        "net_operating_income": 814_114,
        "percentage_noi": 33.9,
        "num_properties": 420,
    },
    {
        "property_type": "outpatient medical",
        "net_operating_income": 380_264,
        "percentage_noi": 15.8,
        "num_properties": 262,
    },
    # The row representing totals is also stored so that it can be queried if needed.
    {
        "property_type": "totals",
        "net_operating_income": 2_403_238,
        "percentage_noi": 100.0,
        "num_properties": 1_313,
    },
]

def create_database(db_path: str):
    """Create the SQLite database and populate it with portfolio data."""
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so that running the script twice is idempotent.
    cur.execute("DROP TABLE IF EXISTS property_portfolio")

    cur.execute(
        """
        CREATE TABLE property_portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_type TEXT NOT NULL,
            net_operating_income REAL NOT NULL,
            percentage_noi REAL NOT NULL,
            num_properties INTEGER NOT NULL
        )
        """
    )

    for row in PORTFOLIO_DATA:
        cur.execute(
            """
            INSERT INTO property_portfolio (
                property_type,
                net_operating_income,
                percentage_noi,
                num_properties
            ) VALUES (?, ?, ?, ?)
            """,
            (
                row["property_type"],
                row["net_operating_income"],
                row["percentage_noi"],
                row["num_properties"],
            ),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()