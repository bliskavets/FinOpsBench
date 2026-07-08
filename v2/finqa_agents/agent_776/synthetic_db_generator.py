import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a minimal sqlite database that stores bonus-depreciation rates.

    We only model the information that is essential for answering the
    question about the 2012 bonus-depreciation percentage. Additional rows
    (e.g., 2011) are inserted to make the environment slightly richer and to
    enable multi-hop reasoning in later steps.
    """
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Drop the table if it already exists so the script is idempotent
    cursor.execute("DROP TABLE IF EXISTS bonus_depreciation_rates;")

    # Create the table
    cursor.execute(
        """
        CREATE TABLE bonus_depreciation_rates (
            year INTEGER PRIMARY KEY,
            qualified_investment_type TEXT DEFAULT 'capital additions',
            bonus_rate_percent INTEGER NOT NULL
        );
        """
    )

    # Populate with the key information extracted from the scenario
    data = [
        (2011, 'capital additions', 100),  # 100% bonus depreciation for 2011
        (2012, 'capital additions', 50),   # 50% bonus depreciation for 2012
    ]

    cursor.executemany(
        "INSERT INTO bonus_depreciation_rates (year, qualified_investment_type, bonus_rate_percent) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
