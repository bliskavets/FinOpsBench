import argparse
import sqlite3


def create_database(db_path: str):
    """Create a minimal SQLite database containing weighted average risk-free interest rates
    for the years that appear in the scenario (2006-2008).
    The table is sufficient for calculating any year-over-year percentage change.
    """

    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()

    # Drop table if it already exists to allow repeatable generation
    cursor.execute("DROP TABLE IF EXISTS weighted_avg_risk_free_rates;")

    # Create table
    cursor.execute(
        """
        CREATE TABLE weighted_avg_risk_free_rates (
            year INTEGER PRIMARY KEY,
            rate_percent REAL  -- stored as percentage, e.g. 2.58 for 2.58%
        );
        """
    )

    # Insert the synthetic data derived from the scenario
    data = [
        (2006, 5.08),
        (2007, 5.02),
        (2008, 2.58),
    ]
    cursor.executemany(
        "INSERT INTO weighted_avg_risk_free_rates (year, rate_percent) VALUES (?, ?);",
        data,
    )

    connection.commit()
    connection.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
